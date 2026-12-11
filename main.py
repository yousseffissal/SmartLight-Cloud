
import sys
import threading

from pathlib import Path
from queue import Queue, Empty

import customtkinter as ctk


# ==========================================
# PROJECT PATHS
# ==========================================

PROJECT_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = PROJECT_DIR / "scripts"

sys.path.insert(0, str(SCRIPTS_DIR))


from scripts.camera_manager import CameraManager
from scripts.process_frames import FrameProcessor
from scripts.config.camera_registry import CAMERAS

from gui.dashboard import Dashboard


# ==========================================
# GLOBAL VARIABLES
# ==========================================

shutdown_event = threading.Event()

connection_queue = Queue()

camera_manager = None
processing_thread = None
camera_shutdown_thread = None

dashboard = None
root = None

shutdown_started = False
cameras_started = False


# ==========================================
# AZURE PROCESSING THREAD
# ==========================================

def processing_worker():

    processor = None

    try:

        print("[INFO] Initializing Azure connection...")

        processor = FrameProcessor()

        connection_queue.put(("CONNECTED", None))

        print("[READY] Azure connection established.")

        while not shutdown_event.is_set():

            frame_data = camera_manager.get_frame(timeout=0.5)

            if frame_data is None:
                continue

            camera_id, frame, capture_datetime = frame_data

            # Send frame to Azure and save numerical results.
            # Dashboard does not receive processing statistics.

            processor.process_frame(
                camera_id=camera_id,
                frame=frame,
                capture_datetime=capture_datetime
            )

    except Exception as error:

        print(f"[ERROR] Processing worker: {error}")

        connection_queue.put(("ERROR", str(error)))

    finally:

        if processor is not None:

            processor.close()

            print("[INFO] Azure connection closed.")

        print("[INFO] Processing thread finished.")


# ==========================================
# UPDATE APPLICATION EVENTS
# ==========================================

def refresh_events():

    global cameras_started

    if shutdown_started:
        return

    while True:

        try:
            status, message = connection_queue.get_nowait()

        except Empty:
            break

        if status == "CONNECTED":

            print("[READY] Starting configured cameras...")

            if not cameras_started:

                camera_manager.start()
                cameras_started = True

        elif status == "ERROR":

            print(f"[AZURE CONNECTION ERROR] {message}")

    root.after(200, refresh_events)


# ==========================================
# APPLICATION SHUTDOWN
# ==========================================

def close_application():

    global shutdown_started
    global camera_shutdown_thread

    if shutdown_started:
        return

    shutdown_started = True

    print("[INFO] Shutdown requested.")

    shutdown_event.set()

    # Prevent multiple close requests.
    root.protocol("WM_DELETE_WINDOW", lambda: None)

    # Stop cameras in a background thread.
    camera_shutdown_thread = threading.Thread(
        target=camera_manager.stop,
        daemon=True,
        name="SLS-Camera-Shutdown"
    )

    camera_shutdown_thread.start()

    root.after(100, check_shutdown)


def check_shutdown():

    camera_finished = (
        camera_shutdown_thread is None
        or not camera_shutdown_thread.is_alive()
    )

    processing_finished = (
        processing_thread is None
        or not processing_thread.is_alive()
    )

    if camera_finished and processing_finished:

        print("[INFO] All threads finished.")
        print("[INFO] Application shutdown completed.")

        root.destroy()

        return

    root.after(200, check_shutdown)


# ==========================================
# MAIN APPLICATION
# ==========================================

def main():

    global camera_manager
    global processing_thread
    global dashboard
    global root

    print("=" * 55)
    print("             SMART LIGHTING SYSTEM")
    print("               CAMERA CONTROL")
    print("=" * 55)

    print(f"[INFO] Configured cameras: {len(CAMERAS)}")

    try:

        # Initialize camera manager.

        camera_manager = CameraManager()

        # Create GUI.

        root = ctk.CTk()

        dashboard = Dashboard(
            root=root,
            cameras=CAMERAS,
            camera_manager=camera_manager
        )

        dashboard.set_close_callback(close_application)

        # Start Azure processing thread.

        processing_thread = threading.Thread(
            target=processing_worker,
            daemon=True,
            name="SLS-Azure-Processing"
        )

        processing_thread.start()

        # Start GUI event updates.

        root.after(200, refresh_events)

        print("[INFO] Dashboard initialized.")
        print("[INFO] Waiting for Azure connection...")

        root.mainloop()

    except KeyboardInterrupt:

        print("\n[INFO] Application interrupted.")

        shutdown_event.set()

        if camera_manager is not None:
            camera_manager.stop()

    except Exception as error:

        print(f"[ERROR] Application startup failed: {error}")

        shutdown_event.set()

        if camera_manager is not None:
            camera_manager.stop()

        raise


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":
    main()
