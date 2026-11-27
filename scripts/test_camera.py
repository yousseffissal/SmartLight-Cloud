import time
import cv2
import yt_dlp

YOUTUBE_URL = "https://www.youtube.com/live/DjdUEyjx8GM?si=nuVJeL6HdRThrNgW"

print("Extracting live stream URL...")

ydl_options = {
    "format": "230",
    "quiet": True,
    "no_warnings": False,
    "js_runtimes": {
        "deno": {}
    },
}

try:
    with yt_dlp.YoutubeDL(ydl_options) as ydl:
        info = ydl.extract_info(YOUTUBE_URL, download=False)
        stream_url = info["url"]

    print("Stream URL extracted successfully!")
    print("Connecting to camera stream...")

    cap = cv2.VideoCapture(stream_url, cv2.CAP_FFMPEG)

    if not cap.isOpened():
        raise RuntimeError("OpenCV could not open the video stream.")

    print("Camera connected successfully!")
    print("Press Q to close the window.")

    last_frame_time = time.time()

    while True:
        ret, frame = cap.read()

        current_time = time.time()
        delay = current_time - last_frame_time

        if delay > 2:
            print(f"Stream delay detected: {delay:.2f} seconds")

        last_frame_time = current_time

        if not ret:
            print("Unable to read the next frame.")
            break

        cv2.imshow("Shinjuku Live Camera", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

except Exception as error:
    print(f"ERROR: {error}")

finally:
    if "cap" in locals():
        cap.release()

    cv2.destroyAllWindows()
    print("Camera connection closed.")
