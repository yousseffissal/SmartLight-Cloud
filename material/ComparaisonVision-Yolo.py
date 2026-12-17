import os
import cv2
import requests
from pathlib import Path
from dotenv import load_dotenv
from ultralytics import YOLO

load_dotenv()

endpoint = os.getenv("AZURE_VISION_ENDPOINT").rstrip("/")
key = os.getenv("AZURE_VISION_KEY")

model = YOLO("scripts/yolov8n.pt")

for path in sorted(Path("material/accuracy").iterdir()):

    if path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
        continue

    frame = cv2.imread(str(path))

    if frame is None:
        print(f"Cannot read: {path.name}")
        continue

    success, jpeg = cv2.imencode(
        ".jpg", frame,
        [cv2.IMWRITE_JPEG_QUALITY, 90]
    )

    if not success:
        continue

    same_frame = cv2.imdecode(jpeg, cv2.IMREAD_COLOR)

    # YOLO
    results = model.predict(
        same_frame,
        conf=0.5,
        classes=[0],
        verbose=False
    )

    yolo_count = len(results[0].boxes)

    # Azure Vision
    response = requests.post(
        endpoint + "/computervision/imageanalysis:analyze",
        params={
            "api-version": "2024-02-01",
            "features": "people"
        },
        headers={
            "Ocp-Apim-Subscription-Key": key,
            "Content-Type": "application/octet-stream"
        },
        data=jpeg.tobytes(),
        timeout=30
    )

    response.raise_for_status()

    people = response.json()["peopleResult"]["values"]

    vision_count = sum(
        person["confidence"] >= 0.5
        for person in people
    )

    print(
        f"{path.name} | "
        f"YOLO: {yolo_count} | "
        f"Azure Vision: {vision_count}"
    )