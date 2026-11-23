from pathlib import Path
from datetime import datetime
from time import perf_counter, sleep
import csv

import cv2
from ultralytics import YOLO


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

PROJECT_DIR = Path(__file__).resolve().parents[1]

FRAMES_DIR = PROJECT_DIR / "data" / "frames"
DETECTIONS_DIR = PROJECT_DIR / "results" / "detections"
CSV_PATH = PROJECT_DIR / "results" / "people_count.csv"

MODEL_NAME = "yolov8n.pt"
CONFIDENCE = 0.5
PERSON_CLASS = 0

CHECK_INTERVAL = 2  # Check for new images every 2 seconds


# ==========================================
# INITIALIZATION
# ==========================================

FRAMES_DIR.mkdir(parents=True, exist_ok=True)
DETECTIONS_DIR.mkdir(parents=True, exist_ok=True)
CSV_PATH.parent.mkdir(parents=True, exist_ok=True)

FIELDNAMES = [
    "image_name",
    "capture_datetime",
    "people_count",
    "processing_time_seconds"
]


# ==========================================
# TIMESTAMP EXTRACTION
# ==========================================

def extract_timestamp(filename):

    formats = [
        "%Y-%m-%d_%H-%M-%S",
        "%Y%m%d_%H%M%S"
    ]

    for date_format in formats:
        try:
            date_part = filename.stem.replace("frame_", "")
            return datetime.strptime(
                date_part,
                date_format
            ).isoformat(sep=" ")

        except ValueError:
            continue

    return "Unknown"


# ==========================================
# LOAD PROCESSED IMAGE NAMES
# ==========================================

def load_processed_images():

    processed_images = set()

    if CSV_PATH.exists():

        with open(
            CSV_PATH,
            "r",
            newline="",
            encoding="utf-8"
        ) as csv_file:

            reader = csv.DictReader(csv_file)

            for row in reader:
                if row.get("image_name"):
                    processed_images.add(row["image_name"])

    return processed_images


# ==========================================
# PROCESS ONE IMAGE
# ==========================================

def process_image(model, image_path):

    start_time = perf_counter()

    results = model.predict(
        source=str(image_path),
        conf=CONFIDENCE,
        classes=[PERSON_CLASS],
        verbose=False
    )

    processing_time = perf_counter() - start_time

    result = results[0]
    people_count = len(result.boxes)

    annotated_image = result.plot()

    output_path = DETECTIONS_DIR / f"{image_path.stem}_detected.jpg"

    saved = cv2.imwrite(
        str(output_path),
        annotated_image
    )

    if not saved:
        raise RuntimeError(
            f"Could not save {output_path.name}"
        )

    return people_count, processing_time


# ==========================================
# SAVE RESULT TO CSV
# ==========================================

def save_result(image_path, people_count, processing_time):

    file_exists = CSV_PATH.exists() and CSV_PATH.stat().st_size > 0

    with open(
        CSV_PATH,
        "a",
        newline="",
        encoding="utf-8"
    ) as csv_file:

        writer = csv.DictWriter(
            csv_file,
            fieldnames=FIELDNAMES
        )

        if not file_exists:
            writer.writeheader()

        writer.writerow({
            "image_name": image_path.name,
            "capture_datetime": extract_timestamp(image_path),
            "people_count": people_count,
            "processing_time_seconds": round(processing_time, 3)
        })


# ==========================================
# MAIN MONITORING LOOP
# ==========================================

def main():

    print("Loading YOLOv8 model...")
    model = YOLO(MODEL_NAME)

    processed_images = load_processed_images()

    print(f"\nPreviously processed images: {len(processed_images)}")
    print("Monitoring data/frames/ for new images...")
    print("Press CTRL+C to stop.\n")

    try:

        while True:

            image_paths = sorted(
                list(FRAMES_DIR.glob("*.jpg"))
                + list(FRAMES_DIR.glob("*.jpeg"))
                + list(FRAMES_DIR.glob("*.png"))
            )

            for image_path in image_paths:

                if image_path.name in processed_images:
                    continue

                # Verify that the image can be read
                image = cv2.imread(str(image_path))

                if image is None:
                    print(f"Image not ready: {image_path.name}")
                    continue

                print(f"\nNew image detected: {image_path.name}")

                try:

                    people_count, processing_time = process_image(
                        model,
                        image_path
                    )

                    save_result(
                        image_path,
                        people_count,
                        processing_time
                    )

                    # Mark as processed only after successful saving
                    processed_images.add(image_path.name)

                    print(f"People detected: {people_count}")
                    print(f"Processing time: {processing_time:.3f}s")
                    print(f"Saved to: {DETECTIONS_DIR}")

                except Exception as error:

                    print(f"Error processing {image_path.name}: {error}")

            sleep(CHECK_INTERVAL)

    except KeyboardInterrupt:

        print("\nProcessing worker stopped.")

        print(
            f"Total images recorded in this session: "
            f"{len(processed_images)}"
        )


if __name__ == "__main__":
    main()
