
import time
from datetime import datetime

import cv2
import numpy as np

from mss import mss
from pynput.mouse import Listener, Button


# ==========================================
# SCREEN REGION SELECTION
# ==========================================

def select_screen_region():

    positions = []

    print("\n[INFO] Select the screen capture area.")
    print("       Click the TOP-LEFT corner.")
    print("       Then click the BOTTOM-RIGHT corner.\n")

    def on_click(x, y, button, pressed):

        if pressed and button == Button.left:

            positions.append((x, y))

            print(
                f"[INFO] Point {len(positions)} selected: "
                f"x={x}, y={y}"
            )

            if len(positions) == 2:
                return False

    with Listener(on_click=on_click) as listener:
        listener.join()

    if len(positions) != 2:
        raise RuntimeError(
            "[ERROR] Two screen points were not selected."
        )

    x1, y1 = positions[0]
    x2, y2 = positions[1]

    left = min(x1, x2)
    top = min(y1, y2)

    width = abs(x2 - x1)
    height = abs(y2 - y1)

    if width <= 0 or height <= 0:
        raise ValueError(
            "[ERROR] Invalid screen region. "
            "[ERROR] Select two different points."
        )

    return {
        "left": left,
        "top": top,
        "width": width,
        "height": height
    }


# ==========================================
# SCREEN CAPTURE
# ==========================================

def camera_screen(
    processor,
    capture_interval,
):

    try:

        bounding_box = select_screen_region()

        print(
            f"\n[INFO] Screen resolution: "
            f"{bounding_box['width']}x{bounding_box['height']}"
        )

        print(f"[INFO] Capture interval: {capture_interval} seconds")
        print("[INFO] Screen capture started. Press Q to stop.\n")

        next_capture_time = time.monotonic()

        with mss() as sct:

            while True:

                screenshot = sct.grab(bounding_box)

                frame = cv2.cvtColor(
                    np.array(screenshot),
                    cv2.COLOR_BGRA2BGR
                )

                current_time = time.monotonic()

                if current_time >= next_capture_time:

                    capture_datetime = datetime.now()

                    processor.process_frame(
                        frame,
                        capture_datetime
                    )

                    next_capture_time = (
                        time.monotonic() + capture_interval
                    )

                cv2.imshow(
                    "SLS - MSS Screen Capture",
                    frame
                )

                if cv2.waitKey(1) & 0xFF == ord("q"):

                    print("\n[INFO] Screen capture stopped by user.")
                    break

                del frame
                del screenshot

    except KeyboardInterrupt:

        print("\n[INFO] Screen capture interrupted.")

    finally:

        cv2.destroyAllWindows()

        print("[INFO] Screen capture closed.")
