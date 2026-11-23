from pathlib import Path
from datetime import datetime
import time

import cv2
import numpy as np
from mss import mss
from pynput.mouse import Listener, Button


# ==========================================
# SCREEN REGION SELECTION
# ==========================================

def select_screen_region():

    positions = []

    print("\nSelect the screen capture area.")
    print("Click the TOP-LEFT corner.")
    print("Then click the BOTTOM-RIGHT corner.\n")

    def on_click(x, y, button, pressed):

        if pressed and button == Button.left:

            positions.append((x, y))

            print(
                f"Point {len(positions)} selected: "
                f"x={x}, y={y}"
            )

            if len(positions) == 2:
                return False

    with Listener(on_click=on_click) as listener:
        listener.join()

    if len(positions) != 2:
        raise RuntimeError(
            "Two screen points were not selected."
        )

    x1, y1 = positions[0]
    x2, y2 = positions[1]

    left = min(x1, x2)
    top = min(y1, y2)

    width = abs(x2 - x1)
    height = abs(y2 - y1)

    if width <= 0 or height <= 0:
        raise ValueError(
            "Invalid screen region. "
            "Select two different points."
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
    frames_dir,
    capture_interval,
    max_frames
):

    frames_dir = Path(frames_dir)

    frames_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    try:

        bounding_box = select_screen_region()

        print("\nSelected screen region:")
        print(bounding_box)

        frame_count = 0

        next_capture_time = time.monotonic()

        with mss() as sct:

            print("\nScreen capture started.")
            print(
                f"Capturing every {capture_interval} seconds."
            )
            print(f"Maximum frames: {max_frames}")
            print("Press Q to stop.\n")

            while frame_count < max_frames:

                # Capture selected screen region
                screenshot = sct.grab(bounding_box)

                # Convert MSS image to OpenCV BGR format
                frame = cv2.cvtColor(
                    np.array(screenshot),
                    cv2.COLOR_BGRA2BGR
                )

                current_time = time.monotonic()

                # Save one image every configured interval
                if current_time >= next_capture_time:

                    timestamp = datetime.now().strftime(
                        "%Y-%m-%d_%H-%M-%S"
                    )

                    filename = f"frame_{timestamp}.jpg"

                    output_path = frames_dir / filename

                    saved = cv2.imwrite(
                        str(output_path),
                        frame
                    )

                    if saved:

                        frame_count += 1

                        print(
                            f"[{frame_count}/{max_frames}] "
                            f"Saved: {filename}"
                        )

                    else:

                        print(
                            f"Failed to save: {filename}"
                        )

                    next_capture_time = (
                        current_time + capture_interval
                    )

                # Display captured screen region
                cv2.imshow(
                    "SLS - MSS Screen Capture",
                    frame
                )

                if cv2.waitKey(1) & 0xFF == ord("q"):

                    print("\nScreen capture stopped by user.")

                    break

        print(
            f"\nTotal frames captured: {frame_count}"
        )

        print(f"Images saved in: {frames_dir}")

    except KeyboardInterrupt:

        print("\nScreen capture interrupted.")

    finally:

        cv2.destroyAllWindows()

        print("Screen capture closed.")
