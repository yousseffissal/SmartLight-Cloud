from datetime import datetime
import time

import cv2

from config.camera_config import (
    SOURCE_TYPE,
    CAPTURE_INTERVAL,
)

from camera_source import open_camera_stream
from camera_screen import camera_screen
from process_frames import FrameProcessor


# ==========================================
# NETWORK CAMERA CAPTURE
# YouTube / RTSP
# ==========================================

def capture_network_camera(processor):

    cap = None

    try:

        cap = open_camera_stream()

        print("\n[INFO] Camera connected successfully.")

        ret, frame = cap.read()

        if not ret:
            print("[ERROR] Unable to read video frame.")
            return

        height, width = frame.shape[:2]

        print(f"[INFO] Video resolution: {width}x{height}")
        print("[INFO] Capture started. Press Q to stop.\n")

        next_capture_time = time.monotonic()

        while True:

            current_time = time.monotonic()

            if current_time >= next_capture_time:

                capture_datetime = datetime.now()

                processor.process_frame(
                    frame,
                    capture_datetime
                )

                next_capture_time = (
                    time.monotonic() + CAPTURE_INTERVAL
                )

            cv2.imshow(
                "SLS - Camera Stream",
                frame
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):

                print("\n[INFO] Capture stopped by user.")
                break

            ret, frame = cap.read()

            if not ret:

                print("\n[ERROR] Unable to read video frame.")
                break

    except KeyboardInterrupt:

        print("\n[INFO] Capture interrupted by user.")

    finally:

        if cap is not None:
            cap.release()

        cv2.destroyAllWindows()

        print("[INFO] Video connection closed.")


# ==========================================
# MAIN
# ==========================================

def main():

    print("===================================")
    print("       SMART LIGHTING SYSTEM")
    print("===================================")

    print(f"[INFO] Selected source : {SOURCE_TYPE.upper()}")
    print(f"[INFO] Capture interval: {CAPTURE_INTERVAL} seconds")

    processor = None

    try:

        processor = FrameProcessor()

        if SOURCE_TYPE == "screen":

            camera_screen(
                processor=processor,
                capture_interval=CAPTURE_INTERVAL,
            )

        elif SOURCE_TYPE in {"youtube", "rtsp"}:

            capture_network_camera(processor)

        else:

            raise ValueError(
                f"[ERROR] Unsupported source: {SOURCE_TYPE}"
            )

    finally:

        if processor is not None:
            processor.close()

        print("\n===================================")
        print("       SESSION FINISHED")
        print("===================================")
        print("Results saved in: results/people_count.csv")


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":

    main()
