
from pathlib import Path
from datetime import datetime
from time import perf_counter
import csv

from ultralytics import YOLO


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

PROJECT_DIR = Path(__file__).resolve().parents[1]

CSV_PATH = PROJECT_DIR / "results" / "people_count.csv"

MODEL_NAME = "yolov8n.pt"
CONFIDENCE = 0.5
PERSON_CLASS = 0


FIELDNAMES = [
    "image_name",
    "capture_datetime",
    "people_count",
    "processing_time_seconds"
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

        print("\n[INFO] Loading YOLO model...")

        self.model = YOLO(MODEL_NAME)

        print("[OK] YOLOv8 model loaded successfully.")

        file_exists = (
            CSV_PATH.exists()
            and CSV_PATH.stat().st_size > 0
        )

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

    def process_frame(self, frame, capture_datetime=None):

        if frame is None:
            raise ValueError("Empty frame received.")

        if capture_datetime is None:
            capture_datetime = datetime.now()

        start_time = perf_counter()

        results = self.model.predict(
            source=frame,
            conf=CONFIDENCE,
            classes=[PERSON_CLASS],
            save=False,
            show=False,
            verbose=False
        )

        processing_time = (
            perf_counter() - start_time
        )

        people_count = len(results[0].boxes)

        image_name = (
            f"frame_{capture_datetime.strftime('%Y-%m-%d_%H-%M-%S')}"
        )

        full_datetime = capture_datetime.strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        self.writer.writerow({
            "image_name": image_name,
            "capture_datetime": full_datetime,
            "people_count": people_count,
            "processing_time_seconds": round(
                processing_time,
                3
            )
        })

        self.csv_file.flush()

        print(
            f"[RESULT] {full_datetime} | "
            f"People: {people_count} | "
            f"Processing time: {processing_time:.3f}s",
            flush=True
        )

        del results

        return people_count, processing_time

    # ======================================
    # CLOSE PROCESSOR
    # ======================================

    def close(self):

        if not self.csv_file.closed:
            self.csv_file.close()
