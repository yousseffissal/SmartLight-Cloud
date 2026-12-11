import csv
import threading
import time

from datetime import datetime
from pathlib import Path
from queue import Empty, Full, Queue

from scripts.camera_source import open_camera_stream
from scripts.config.camera_registry import CAMERAS
from scripts.terminal_output import processing_log


PROJECT_DIR = Path(__file__).resolve().parents[1]
CAMERA_AVAILABILITY_CSV_PATH = (
    PROJECT_DIR / "results" / "camera_availability.csv"
)
CAMERA_AVAILABILITY_FIELDS = [
    "timestamp",
    "camera_id",
    "event",
    "reason",
]

RECONNECT_INITIAL_BACKOFF_SECONDS = 1
RECONNECT_MAX_BACKOFF_SECONDS = 30


class CameraManager:

    def __init__(self, cameras=None, queue_size=None):
        self.cameras = CAMERAS if cameras is None else cameras

        if not self.cameras:
            raise ValueError("At least one camera must be configured.")

        camera_ids = [camera["camera_id"] for camera in self.cameras]
        if len(camera_ids) != len(set(camera_ids)):
            raise ValueError("Camera IDs must be unique.")

        for camera in self.cameras:
            if camera["capture_interval"] <= 0:
                raise ValueError(
                    f"{camera['camera_id']}: "
                    "Capture interval must be positive."
                )

        if queue_size is None:
            queue_size = len(self.cameras) * 2

        self.frame_queue = Queue(maxsize=queue_size)
        self.stop_event = threading.Event()
        self.initial_decision_event = threading.Event()
        self.initial_condition = threading.Condition()
        self.availability_lock = threading.Lock()

        self.camera_configs = {
            camera["camera_id"]: camera
            for camera in self.cameras
        }
        self.camera_status = {
            camera_id: "STOPPED"
            for camera_id in self.camera_configs
        }
        self.camera_generation = {
            camera_id: 0
            for camera_id in self.camera_configs
        }

        self.threads = {}
        self.initial_ready = set()
        self.initial_failures = {}
        self.initial_check_passed = False
        self.processing_started = False
        self.started = False

    def start_initial_check(self):
        if self.stop_event.is_set():
            raise RuntimeError("Camera manager has been shut down.")
        if self.started:
            raise RuntimeError("Camera checks have already been started.")

        self.started = True
        processing_log("[CAMERAS] Starting all configured cameras...")

        for camera in self.cameras:
            camera_id = camera["camera_id"]
            with self.availability_lock:
                self.camera_status[camera_id] = "CONNECTING"

            processing_log(
                f"[CAMERA] {camera_id} | Status: CONNECTING"
            )

            thread = threading.Thread(
                target=self.camera_worker,
                args=(camera,),
                daemon=True,
                name=f"SLS-{camera_id}",
            )
            self.threads[camera_id] = thread
            thread.start()

    def wait_for_initial_check(self):
        with self.initial_condition:
            while True:
                if self.initial_failures or self.stop_event.is_set():
                    return False

                if len(self.initial_ready) == len(self.camera_configs):
                    self.initial_check_passed = True
                    return True

                self.initial_condition.wait()

    def get_initial_failures(self):
        with self.initial_condition:
            return self.initial_failures.copy()

    def start_processing(self):
        with self.initial_condition:
            if not self.initial_check_passed:
                raise RuntimeError(
                    "Cannot start processing before all cameras pass "
                    "the initial connection check."
                )

            self.processing_started = True
            self.initial_decision_event.set()

    def camera_worker(self, camera_config):
        camera_id = camera_config["camera_id"]
        cap = None

        try:
            cap = open_camera_stream(camera_config)
            ret, frame = cap.read()
            if not ret or frame is None:
                raise RuntimeError(
                    "Unable to read a frame during the initial check."
                )
        except Exception as error:
            if cap is not None:
                cap.release()
            self.report_initial_failure(camera_id, error)
            return

        self.report_initial_ready(camera_id)
        self.initial_decision_event.wait()

        if self.stop_event.is_set() or not self.processing_started:
            cap.release()
            return

        self.run_camera(camera_config, cap)

    def report_initial_ready(self, camera_id):
        with self.availability_lock:
            self.camera_status[camera_id] = "RUNNING"

        processing_log(f"[CAMERA] {camera_id} | Status: RUNNING")

        with self.initial_condition:
            self.initial_ready.add(camera_id)
            self.initial_condition.notify_all()

    def report_initial_failure(self, camera_id, error):
        reason = " ".join(str(error).split()) or "Unknown camera error."
        with self.availability_lock:
            self.camera_status[camera_id] = "ERROR"

        processing_log(
            f"[CAMERA ERROR] {camera_id} | "
            f"Initial connection check failed | Reason: {reason}"
        )
        processing_log(f"[STATUS] {camera_id}: ERROR")

        with self.initial_condition:
            self.initial_failures[camera_id] = reason
            self.initial_condition.notify_all()

    def run_camera(self, camera_config, cap):
        camera_id = camera_config["camera_id"]
        capture_interval = camera_config["capture_interval"]
        generation = 0
        pending_recovery = False
        next_capture_time = time.monotonic()

        try:
            while not self.stop_event.is_set():
                try:
                    ret, frame = cap.read()
                    if not ret or frame is None:
                        raise RuntimeError("Unable to read frame.")

                    current_time = time.monotonic()
                    if current_time >= next_capture_time:
                        queued = self.queue_frame(
                            camera_id,
                            generation,
                            frame,
                            datetime.now(),
                        )

                        if pending_recovery and queued:
                            self.report_recovered(camera_id)
                            pending_recovery = False

                        next_capture_time = (
                            current_time + capture_interval
                        )
                except Exception as error:
                    if self.stop_event.is_set():
                        break

                    cap.release()
                    cap = None
                    generation = self.report_runtime_failure(
                        camera_id,
                        generation,
                        error,
                    )

                    cap, recovered_frame = self.reconnect(camera_config)
                    if cap is None:
                        break

                    with self.availability_lock:
                        self.camera_status[camera_id] = "RUNNING"

                    pending_recovery = True
                    queued = self.queue_frame(
                        camera_id,
                        generation,
                        recovered_frame,
                        datetime.now(),
                    )

                    if queued:
                        self.report_recovered(camera_id)
                        pending_recovery = False

                    next_capture_time = (
                        time.monotonic() + capture_interval
                    )
        finally:
            if cap is not None:
                cap.release()
            with self.availability_lock:
                if self.camera_status[camera_id] != "ERROR":
                    self.camera_status[camera_id] = "STOPPED"

    def report_runtime_failure(self, camera_id, generation, error):
        reason = " ".join(str(error).split()) or "Unable to read frame."
        generation += 1

        with self.availability_lock:
            self.camera_status[camera_id] = "ERROR"
            self.camera_generation[camera_id] = generation

        processing_log(
            f"[CAMERA ERROR] {camera_id} | Connection lost | "
            f"Reason: {reason}"
        )
        processing_log(f"[STATUS] {camera_id}: ERROR")
        processing_log(
            "[STATUS] Remaining cameras continue running."
        )

        self.record_availability_event(
            camera_id,
            "DISCONNECTED",
            reason,
        )
        return generation

    def reconnect(self, camera_config):
        retry_delay = RECONNECT_INITIAL_BACKOFF_SECONDS

        while not self.stop_event.wait(retry_delay):
            cap = None

            try:
                cap = open_camera_stream(
                    camera_config,
                    log_progress=False,
                )
                ret, frame = cap.read()
                if not ret or frame is None:
                    raise RuntimeError("Unable to read frame.")
                return cap, frame
            except Exception:
                if cap is not None:
                    cap.release()

                retry_delay = min(
                    retry_delay * 2,
                    RECONNECT_MAX_BACKOFF_SECONDS,
                )

        return None, None

    def report_recovered(self, camera_id):
        self.record_availability_event(camera_id, "RECOVERED", "")
        processing_log(
            f"[CAMERA RECOVERED] {camera_id} | "
            "Successfully reconnected and resumed processing."
        )

    def record_availability_event(self, camera_id, event, reason):
        timestamp = datetime.now().astimezone().isoformat(
            timespec="seconds"
        )

        try:
            with self.availability_lock:
                file_exists = (
                    CAMERA_AVAILABILITY_CSV_PATH.exists()
                    and CAMERA_AVAILABILITY_CSV_PATH.stat().st_size > 0
                )
                CAMERA_AVAILABILITY_CSV_PATH.parent.mkdir(
                    parents=True,
                    exist_ok=True,
                )

                with open(
                    CAMERA_AVAILABILITY_CSV_PATH,
                    "a",
                    newline="",
                    encoding="utf-8",
                ) as csv_file:
                    writer = csv.DictWriter(
                        csv_file,
                        fieldnames=CAMERA_AVAILABILITY_FIELDS,
                    )
                    if not file_exists:
                        writer.writeheader()
                    writer.writerow({
                        "timestamp": timestamp,
                        "camera_id": camera_id,
                        "event": event,
                        "reason": reason,
                    })
        except (OSError, csv.Error) as error:
            processing_log(
                f"[ERROR] Could not record camera availability for "
                f"{camera_id}: {error}"
            )

    def queue_frame(self, camera_id, generation, frame, capture_datetime):
        try:
            self.frame_queue.put_nowait((
                camera_id,
                generation,
                frame.copy(),
                capture_datetime,
            ))
        except Full:
            processing_log(
                f"[WARNING] {camera_id} frame queue is full; "
                "frame skipped."
            )
            return False

        return True

    def get_frame(self, timeout=1):
        deadline = time.monotonic() + timeout

        while not self.stop_event.is_set():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return None

            try:
                camera_id, generation, frame, capture_datetime = (
                    self.frame_queue.get(timeout=remaining)
                )
            except Empty:
                return None

            with self.availability_lock:
                is_current_frame = (
                    self.camera_status.get(camera_id) == "RUNNING"
                    and self.camera_generation.get(camera_id) == generation
                )

            if is_current_frame:
                return camera_id, frame, capture_datetime

        return None

    def get_status(self, camera_id):
        with self.availability_lock:
            return self.camera_status.get(camera_id, "UNKNOWN")

    def get_statuses(self):
        with self.availability_lock:
            return self.camera_status.copy()

    def stop(self):
        if self.stop_event.is_set():
            return

        self.stop_event.set()
        self.initial_decision_event.set()

        with self.initial_condition:
            self.initial_condition.notify_all()

        if self.threads:
            processing_log("[SHUTDOWN] Stopping camera workers...")

        for thread in self.threads.values():
            if thread.ident is not None:
                thread.join()

        for camera_id in self.camera_configs:
            with self.availability_lock:
                if self.camera_status[camera_id] != "ERROR":
                    self.camera_status[camera_id] = "STOPPED"
                status = self.camera_status[camera_id]

            processing_log(f"[CAMERA] {camera_id} | Status: {status}")
