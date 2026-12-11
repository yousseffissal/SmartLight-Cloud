
from pathlib import Path
from datetime import datetime
import csv

from client import SLSClient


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

    def __init__(self):

        CSV_PATH.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.client = SLSClient()

        self.csv_file = None
        self.writer = None

        print("\n[INFO] Initializing frame processor...")

        try:

            self.client.connect()

            self.initialize_csv()

            print("[READY] Frame processor initialized.")
            print(f"[CSV] Results file: {CSV_PATH}")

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

                print("[INFO] Updating existing CSV structure...")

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

    # ======================================
    # PROCESS ONE FRAME
    # ======================================

    def process_frame(
        self,
        camera_id,
        frame,
        capture_datetime=None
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
        result = self.client.process_frame(
            frame=frame,
            image_name=image_name,
            capture_datetime=full_datetime,
            camera_id=camera_id
        )

        # Save numerical results only.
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

        # Display one line for each processed frame.
        print(
            f"[CSV SAVED] {camera_id} | "
            f"{full_datetime} | "
            f"People: {result['people_count']} | "
            f"YOLO: {result['processing_time_seconds']:.3f}s | "
            f"Round Trip: {result['round_trip_time_seconds']:.3f}s",
            flush=True
        )

        return (
            result["people_count"],
            result["processing_time_seconds"]
        )

    # ======================================
    # CLOSE PROCESSOR
    # ======================================

    def close(self):

        if self.csv_file is not None:

            if not self.csv_file.closed:
                self.csv_file.close()

            self.csv_file = None
            self.writer = None

        if self.client is not None:
            self.client.close()
