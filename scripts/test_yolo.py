from pathlib import Path
from time import perf_counter

import cv2
from ultralytics import YOLO


PROJECT_DIR = Path(__file__).resolve().parents[1]

IMAGE_PATH = PROJECT_DIR / "material" / "image.png"
OUTPUT_DIR = PROJECT_DIR / "results" / "detections"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_PATH = OUTPUT_DIR / "image_detected.jpg"


if not IMAGE_PATH.exists():
    raise FileNotFoundError(f"Image not found: {IMAGE_PATH}")


print("Loading YOLOv8 model...")
model = YOLO("yolov8n.pt")


print("Detecting people...")

start_time = perf_counter()

results = model.predict(
    source=str(IMAGE_PATH),
    conf=0.5,
    classes=[0],
    verbose=False
)

processing_time = perf_counter() - start_time


result = results[0]

people_count = len(result.boxes)


annotated_image = result.plot()

cv2.imwrite(str(OUTPUT_PATH), annotated_image)


print("\n===== YOLO DETECTION RESULTS =====")
print(f"People detected: {people_count}")
print(f"Confidence threshold: 0.5")
print(f"Processing time: {processing_time:.3f} seconds")
print(f"Detection image saved at: {OUTPUT_PATH}")
print("==================================")
