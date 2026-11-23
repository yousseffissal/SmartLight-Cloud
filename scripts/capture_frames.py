from pathlib import Path
from datetime import datetime
import time

import cv2

from camera_config import (
    SOURCE_TYPE,
    CAPTURE_INTERVAL,
    MAX_FRAMES
)

from camera_source import open_camera_stream
from camera_screen import camera_screen


# ==========================================
# PROJECT PATHS
# ==========================================

PROJECT_DIR = Path(__file__).resolve().parents[1]

FRAMES_DIR = PROJECT_DIR / "data" / "frames"

FRAMES_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ==========================================
# NETWORK CAMERA CAPTURE
# YouTube / RTSP
# ==========================================

def capture_network_camera():

    cap = None
    frame_count = 0

    try:

        cap = open_camera_stream()

        print("Camera connected successfully!")

        print(
            f"\nCapturing one frame every "
            f"{CAPTURE_INTERVAL} seconds."
        )

        print("Press Q to stop.\n")

        next_capture_time = time.monotonic()

        while frame_count < MAX_FRAMES:

            ret, frame = cap.read()

            if not ret:

                print(
                    "Unable to read frame. "
                    "Stopping capture."
                )

                break

            if frame_count == 0:

                height, width = frame.shape[:2]

                print(
                    f"Video resolution: {width}x{height}\n"
                )

            current_time = time.monotonic()

            if current_time >= next_capture_time:

                timestamp = datetime.now().strftime(
                    "%Y-%m-%d_%H-%M-%S"
                )

                filename = f"frame_{timestamp}.jpg"

                output_path = FRAMES_DIR / filename

                saved = cv2.imwrite(
                    str(output_path),
                    frame
                )

                if saved:

                    frame_count += 1

                    print(
                        f"[{frame_count}/{MAX_FRAMES}] "
                        f"Saved: {filename}"
                    )

                else:

                    print(
                        f"Failed to save: {filename}"
                    )

                next_capture_time = (
                    current_time + CAPTURE_INTERVAL
                )

            cv2.imshow(
                "SLS - Raw Camera Frames",
                frame
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):

                print("\nCapture stopped by user.")

                break

        print(
            f"\nTotal frames captured: {frame_count}"
        )

        print(f"Images saved in: {FRAMES_DIR}")

    except KeyboardInterrupt:

        print("\nCapture interrupted by user.")

    finally:

        if cap is not None:

            cap.release()

        cv2.destroyAllWindows()

        print("Video connection closed.")


# ==========================================
# MAIN
# ==========================================

def main():

    print("===================================")
    print("       SMART LIGHTING SYSTEM")
    print("===================================")

    print(f"Selected source: {SOURCE_TYPE}")

    print(f"Capture interval: {CAPTURE_INTERVAL}s")
    print(f"Maximum frames: {MAX_FRAMES}")

    # --------------------------------------
    # SOURCE 1: SCREEN (MSS)
    # --------------------------------------

    if SOURCE_TYPE == "screen":

        camera_screen(
            frames_dir=FRAMES_DIR,
            capture_interval=CAPTURE_INTERVAL,
            max_frames=MAX_FRAMES
        )

    # --------------------------------------
    # SOURCE 2: YOUTUBE
    # SOURCE 3: RTSP
    # --------------------------------------

    elif SOURCE_TYPE in {"youtube", "rtsp"}:

        capture_network_camera()

    else:

        raise ValueError(
            f"Unsupported source: {SOURCE_TYPE}"
        )


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":

    main()
