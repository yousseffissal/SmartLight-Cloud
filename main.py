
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
from scripts.terminal_output import (
    CameraTerminal,
    camera_log,
    processing_log
)

from gui.dashboard import Dashboard


# ==========================================
# GLOBAL VARIABLES
# ==========================================

shutdown_event = threading.Event()

connection_queue = Queue()

camera_manager = None
processing_thread = None
camera_shutdown_thread = None
monitor_start_thread = None
frame_processor = None

dashboard = None
root = None
camera_terminal = None

shutdown_started = False
cameras_started = False
monitoring_attempted = False
reported_camera_errors = set()


# ==========================================
# AZURE PROCESSING THREAD
# ==========================================

def processing_worker():

    processor = None

    try:

        processor = FrameProcessor()

        connection_queue.put(("IMAGE_CONNECTED", processor))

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

        if processor is None:
            processing_log(f"[ERROR] Client initialization failed: {error}")
        else:
            processing_log(f"[ERROR] Frame processing failed: {error}")

        connection_queue.put(("ERROR", str(error)))

    finally:

        if (
            monitor_start_thread is not None
            and monitor_start_thread.is_alive()
        ):
            monitor_start_thread.join()

        if processor is not None:

            processor.close()


def monitoring_worker(processor):

    try:

        if shutdown_event.is_set():
            return

        processor.start_monitoring()
        connection_queue.put(("MONITORING_STARTED", None))

    except Exception as error:

        connection_queue.put(("MONITORING_ERROR", str(error)))


def start_monitoring_when_cameras_are_ready():

    global monitoring_attempted
    global monitor_start_thread

    if (
        frame_processor is None
        or not cameras_started
        or monitoring_attempted
        or shutdown_started
    ):
        return

    statuses = camera_manager.get_statuses()
    camera_ids = [
        camera["camera_id"]
        for camera in camera_manager.cameras
    ]

    for camera_id in camera_ids:

        status = statuses.get(camera_id, "UNKNOWN")

        if status == "ERROR":

            if camera_id not in reported_camera_errors:
                camera_log(
                    f"[ERROR] Resource Monitoring not started: "
                    f"Camera: {camera_id} | Status: {status}"
                )
                reported_camera_errors.add(camera_id)

        else:
            reported_camera_errors.discard(camera_id)

    if not all(
        statuses.get(camera_id) == "RUNNING"
        for camera_id in camera_ids
    ):
        return

    camera_log("[READY] All cameras are running successfully.")
    monitoring_attempted = True

    monitor_start_thread = threading.Thread(
        target=monitoring_worker,
        args=(frame_processor,),
        daemon=True,
        name="SLS-Monitor-Startup"
    )

    try:
        monitor_start_thread.start()
    except Exception as error:
        processing_log(
            f"[ERROR] Could not start Azure Resource Monitoring: {error}"
        )

# ==========================================
# UPDATE APPLICATION EVENTS
# ==========================================

def refresh_events():

    global cameras_started
    global frame_processor

    if shutdown_started:
        return

    while True:

        try:
            status, payload = connection_queue.get_nowait()

        except Empty:
            break

        if status == "IMAGE_CONNECTED":

            frame_processor = payload
            camera_log("[READY] Starting configured cameras...")

            if not cameras_started:

                camera_manager.start()
                cameras_started = True

        elif status == "MONITORING_STARTED":
            processing_log("[MONITORING] Resource monitoring started.")

        elif status == "MONITORING_ERROR":
            processing_log(
                f"[ERROR] Azure Resource Monitoring failed: {payload}"
            )

    start_monitoring_when_cameras_are_ready()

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

    camera_log("[INFO] Shutdown requested from Dashboard.")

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

        camera_log("[INFO] All threads finished.")
        camera_log("[INFO] Application shutdown completed.")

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
    global camera_terminal

    try:

        camera_terminal = CameraTerminal()
        camera_terminal.start()

        processing_log("=" * 75)
        processing_log("                    SMART LIGHTING SYSTEM")
        processing_log("                         CLIENT SERVER")
        processing_log("=" * 75)
        processing_log("")
        processing_log("[STARTUP] Initializing Smart Lighting System...")
        processing_log("[STARTUP] Loading camera configurations...")
        processing_log(
            f"[READY] {len(CAMERAS)} cameras configured successfully."
        )
        processing_log("")
        processing_log("-" * 55)

        camera_log(
            f"[INFO] Configured cameras: {len(CAMERAS)}"
        )

        # Initialize camera manager.

        camera_manager = CameraManager()
        camera_manager.show_status()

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

        root.mainloop()

    except KeyboardInterrupt:

        camera_log("[INFO] Application interrupted.")

        shutdown_event.set()

        if camera_manager is not None:
            camera_manager.stop()

    except Exception as error:

        processing_log(f"[ERROR] Application startup failed: {error}")

        shutdown_event.set()

        if camera_manager is not None:
            camera_manager.stop()

        raise

    finally:

        if camera_terminal is not None:
            if camera_terminal.connection is not None:
                camera_log("[INFO] Camera control terminal closing.")
            camera_terminal.close()
            camera_terminal = None


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":
    main()
