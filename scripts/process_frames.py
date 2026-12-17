
from pathlib import Path
from datetime import datetime
import csv
import os
import threading
import math
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED

from client import SLSClient
from scripts.terminal_output import processing_log


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

PROJECT_DIR = Path(__file__).resolve().parents[1]

CSV_PATH = PROJECT_DIR / "results" / "people_count.csv"

FIELDNAMES = [
    "camera_id",
    "image_name",
    "capture_datetime",
    "people_count",
    "processing_time_seconds",
    "round_trip_time_seconds"
]


# ==========================================
# FRAME PROCESSOR
# ==========================================

class FrameProcessor:

    def __init__(self, client=None):

        CSV_PATH.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.client = client if client is not None else SLSClient()

        self.csv_file = None
        self.writer = None

        # One persistent connection per sender; the first uses the original
        # client, whose separate monitoring connection is kept unchanged.
        self.worker_count = int(os.getenv("SLS_WORKERS", "4"))
        if self.worker_count < 1:
            raise ValueError("SLS_WORKERS must be at least 1")
        self.executor = None
        self.pending = set()
        self.worker_context = threading.local()
        self.worker_clients = []
        self.worker_lock = threading.Lock()
        self.csv_lock = threading.Lock()
        self.load_test = os.getenv("SLS_LOAD_TEST", "false").lower() == "true"
        self.deadline = float(os.getenv("CAPTURE_INTERVAL", "5")) if self.load_test else 0
        self.test_lock = threading.Lock()
        self.test_latencies = []
        self.test_failures = 0

        try:

            if self.client.connection is None:
                self.client.connect()

            self.initialize_csv()

        except Exception:

            self.close()
            raise

    # ======================================
    # CSV INITIALIZATION
    # ======================================

    def initialize_csv(self):

        file_exists = (
            CSV_PATH.exists()
            and CSV_PATH.stat().st_size > 0
        )

        if file_exists:

            with open(
                CSV_PATH,
                "r",
                newline="",
                encoding="utf-8-sig"
            ) as file:

                reader = csv.DictReader(file)

                old_fields = reader.fieldnames or []
                old_rows = list(reader)

            if old_fields != FIELDNAMES:

                if not set(old_fields).issubset(set(FIELDNAMES)):
                    raise ValueError(
                        "Existing CSV contains unexpected columns."
                    )

                with open(
                    CSV_PATH,
                    "w",
                    newline="",
                    encoding="utf-8"
                ) as file:

                    writer = csv.DictWriter(
                        file,
                        fieldnames=FIELDNAMES
                    )

                    writer.writeheader()

                    for row in old_rows:

                        writer.writerow({
                            field: row.get(field, "")
                            for field in FIELDNAMES
                        })

        self.csv_file = open(
            CSV_PATH,
            "a",
            newline="",
            encoding="utf-8"
        )

        self.writer = csv.DictWriter(
            self.csv_file,
            fieldnames=FIELDNAMES
        )

        if not file_exists:

            self.writer.writeheader()
            self.csv_file.flush()

    def start_monitoring(self):

        self.client.connect_monitor()

    # ======================================
    # PARALLEL FRAME SUBMISSION
    # ======================================

    def submit_frame(self, camera_id, frame, capture_datetime=None):

        if self.executor is None:
            self.executor = ThreadPoolExecutor(
                max_workers=self.worker_count,
                thread_name_prefix="SLS-Sender"
            )

        # Bound outstanding tasks: retain the original camera queue.
        done = {future for future in self.pending if future.done()}
        self.pending.difference_update(done)
        for future in done:
            future.result()

        if len(self.pending) >= self.worker_count:
            done, self.pending = wait(
                self.pending,
                return_when=FIRST_COMPLETED
            )
            for future in done:
                future.result()

        self.pending.add(self.executor.submit(
            self._process_in_worker, camera_id, frame, capture_datetime
        ))

    def _get_worker_client(self):

        client = getattr(self.worker_context, "client", None)
        if client is None:
            with self.worker_lock:
                if not self.worker_clients:
                    client = self.client
                else:
                    client = SLSClient(
                        host=self.client.host,
                        port=self.client.port,
                        quiet=True
                    )
                self.worker_context.client = client
                self.worker_clients.append(client)
        return client

    def _process_in_worker(self, camera_id, frame, capture_datetime):

        client = self._get_worker_client()

        try:
            if client.connection is None:
                client.connect()
        except (OSError, ValueError) as error:
            client.close_image()
            if self.load_test:
                with self.test_lock:
                    self.test_failures += 1
            processing_log(
                f"[ERROR] frame processing failed: {camera_id} | {error}"
            )
            return None

        return self.process_frame(
            camera_id=camera_id,
            frame=frame,
            capture_datetime=capture_datetime,
            client=client
        )

    # ======================================
    # PROCESS ONE FRAME
    # ======================================

    def process_frame(
        self,
        camera_id,
        frame,
        capture_datetime=None,
        client=None
    ):

        if frame is None:
            raise ValueError("Empty frame received.")

        if capture_datetime is None:
            capture_datetime = datetime.now().astimezone()

        if not isinstance(capture_datetime, datetime):
            raise TypeError(
                "capture_datetime must be a datetime object."
            )

        full_datetime = capture_datetime.isoformat(
            timespec="seconds"
        )

        image_name = (
            f"{camera_id}_"
            f"{capture_datetime.strftime('%Y-%m-%d_%H-%M-%S-%f')}"
        )

        # Send frame to Azure and receive YOLO results.
        active_client = self.client if client is None else client
        try:
            result = active_client.process_frame(
                frame=frame,
                image_name=image_name,
                capture_datetime=full_datetime,
                camera_id=camera_id
            )
        except (OSError, ValueError) as error:
            if client is None:
                raise
            # Invalidate only the affected image connection. The next frame
            # on this worker will reconnect without stopping the monitor.
            active_client.close_image()
            if self.load_test:
                with self.test_lock:
                    self.test_failures += 1
            processing_log(
                f"[ERROR] frame processing failed: {camera_id} | {error}"
            )
            return None

        if self.load_test:
            now = datetime.now(capture_datetime.tzinfo)
            latency = (now - capture_datetime).total_seconds()
            with self.test_lock:
                self.test_latencies.append(max(0.0, latency))

        # Save numerical results only.
        with self.csv_lock:
            self.writer.writerow({

                "camera_id": camera_id,

                "image_name": result["image_name"],

                "capture_datetime": result["capture_datetime"],

                "people_count": result["people_count"],

                "processing_time_seconds": round(
                    result["processing_time_seconds"],
                    3
                ),

                "round_trip_time_seconds": round(
                    result["round_trip_time_seconds"],
                    3
                )

            })

            self.csv_file.flush()

        display_datetime = result["capture_datetime"].replace(
            "T",
            " ",
            1
        )

        processing_log(
            f"[RESULT] Camera: {camera_id} | "
            f"DateTime: {display_datetime} | "
            f"People: {result['people_count']} | "
            f"YOLO: {result['processing_time_seconds']:.3f}s | "
            f"Round Trip: {result['round_trip_time_seconds']:.3f}s"
        )

        return (
            result["people_count"],
            result["processing_time_seconds"]
        )

    def benchmark_results(self):
        with self.test_lock:
            latencies = sorted(self.test_latencies)
            count = len(latencies)
            return {
                "deadline": self.deadline,
                "completed": count,
                "on_time": sum(value <= self.deadline for value in latencies),
                "failed": self.test_failures,
                "mean_latency": sum(latencies) / count if count else 0.0,
                "max_latency": latencies[-1] if count else 0.0,
                "p95_latency": latencies[math.ceil(.95 * count)-1] if count else 0.0,
            }

    # ======================================
    # CLOSE PROCESSOR
    # ======================================

    def close(self):

        # Finish accepted requests before closing their sockets or the CSV.
        if self.executor is not None:
            self.executor.shutdown(wait=True)
            self.executor = None
            for future in self.pending:
                if not future.cancelled():
                    try:
                        future.result()
                    except Exception as error:
                        processing_log(f"[ERROR] frame processing failed: {error}")
            self.pending.clear()

        for worker_client in self.worker_clients:
            if worker_client is not self.client:
                worker_client.close()
        self.worker_clients.clear()

        if self.csv_file is not None:

            if not self.csv_file.closed:
                self.csv_file.close()

            self.csv_file = None
            self.writer = None

        if self.client is not None:
            self.client.close()
