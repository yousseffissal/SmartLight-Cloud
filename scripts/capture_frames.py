
import threading

from camera_manager import CameraManager
from process_frames import FrameProcessor
from config.camera_registry import CAMERAS


# ==========================================
# TERMINAL COMMANDS
# ==========================================

def command_listener(camera_manager, shutdown_event):

    print("\n========== CAMERA CONTROLS ==========")
    print("camera_01 OFF  -> Stop camera 01")
    print("camera_01 ON   -> Start camera 01")
    print("ALL OFF        -> Stop all cameras")
    print("ALL ON         -> Start all cameras")
    print("STATUS         -> Display camera status")
    print("Q              -> Stop the entire system")
    print("=====================================\n")

    while not shutdown_event.is_set():

        try:

            command = input("[SLS COMMAND] ").strip().upper()

        except EOFError:

            shutdown_event.set()
            break

        if not command:
            continue

        parts = command.split()

        # ----------------------------------
        # EXIT SYSTEM
        # ----------------------------------

        if command in {"Q", "QUIT", "EXIT"}:

            print("[INFO] Shutdown requested.")
            shutdown_event.set()
            break

        # ----------------------------------
        # DISPLAY STATUS
        # ----------------------------------

        elif command == "STATUS":

            camera_manager.show_status()

        # ----------------------------------
        # STOP ALL CAMERAS
        # ----------------------------------

        elif command == "ALL OFF":

            print("[INFO] Stopping all cameras...")

            for camera in CAMERAS:
                camera_manager.stop_camera(camera["camera_id"])

            print("[INFO] All cameras stopped.")

        # ----------------------------------
        # START ALL CAMERAS
        # ----------------------------------

        elif command == "ALL ON":

            print("[INFO] Starting all cameras...")

            for camera in CAMERAS:
                camera_manager.start_camera(camera["camera_id"])

            print("[INFO] Start command sent to all cameras.")

        # ----------------------------------
        # INDIVIDUAL CAMERA CONTROL
        # ----------------------------------

        elif len(parts) == 2:

            camera_id = parts[0]
            action = parts[1]

            if action == "OFF":

                camera_manager.stop_camera(camera_id)

            elif action == "ON":

                camera_manager.start_camera(camera_id)

            else:

                print("[ERROR] Invalid action. Use ON or OFF.")

        else:

            print("[ERROR] Invalid command.")
            print("[INFO] Example: camera_01 OFF")


# ==========================================
# MAIN
# ==========================================

def main():

    print("================================================")
    print("             SMART LIGHTING SYSTEM")
    print("           MULTI-CAMERA PROCESSING")
    print("================================================")

    print(f"[INFO] Configured cameras: {len(CAMERAS)}")

    camera_manager = None
    processor = None

    shutdown_event = threading.Event()

    try:

        # ----------------------------------
        # INITIALIZE AZURE CLIENT
        # ----------------------------------

        processor = FrameProcessor()

        # ----------------------------------
        # INITIALIZE CAMERA MANAGER
        # ----------------------------------

        camera_manager = CameraManager()

        # ----------------------------------
        # START CAMERA CAPTURE
        # ----------------------------------

        camera_manager.start()

        # ----------------------------------
        # START COMMAND LISTENER
        # ----------------------------------

        command_thread = threading.Thread(
            target=command_listener,
            args=(camera_manager, shutdown_event),
            daemon=True,
            name="SLS-Command-Listener"
        )

        command_thread.start()

        print("\n[READY] Multi-camera system is running.")
        print("[INFO] YOLO processing is handled sequentially.")
        print("[INFO] Enter Q to stop the entire system.\n")

        # ----------------------------------
        # CENTRAL FRAME PROCESSING LOOP
        # ----------------------------------

        while not shutdown_event.is_set():

            frame_data = camera_manager.get_frame(timeout=1)

            if frame_data is None:
                continue

            camera_id, frame, capture_datetime = frame_data

            # Only this main thread communicates with Azure.
            processor.process_frame(
                camera_id=camera_id,
                frame=frame,
                capture_datetime=capture_datetime
            )

    except KeyboardInterrupt:

        print("\n[INFO] Interrupted by user.")

    except Exception as error:

        print(f"\n[ERROR] System failure: {error}")

    finally:

        shutdown_event.set()

        if camera_manager is not None:
            camera_manager.stop()

        if processor is not None:
            processor.close()

        print("\n================================================")
        print("               SESSION FINISHED")
        print("================================================")
        print("[INFO] Results: results/people_count.csv")


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":
    main()
