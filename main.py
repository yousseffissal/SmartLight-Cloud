import sys

from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = PROJECT_DIR / "scripts"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


from scripts.camera_manager import CameraManager
from scripts.client import SLSClient
from scripts.config.camera_registry import CAMERAS
from scripts.process_frames import FrameProcessor
from scripts.terminal_output import processing_log


def main():
    camera_manager = None
    client = None
    processor = None
    exit_code = 0
    failure_context = "system startup"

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
    processing_log("---")

    try:
        camera_manager = CameraManager(cameras=CAMERAS)
        client = SLSClient()
        failure_context = "Azure Image Processing Server connection"
        client.connect()

        failure_context = "initial camera check"
        camera_manager.start_initial_check()
        if not camera_manager.wait_for_initial_check():
            processing_log(
                "[ERROR] Initial camera check failed. Test not started."
            )
            return 1

        processing_log(
            f"[READY] All {len(camera_manager.cameras)} cameras passed "
            "the initial connection check."
        )
        processing_log("")
        processing_log("---")

        failure_context = "result CSV initialization"
        processor = FrameProcessor(client=client)
        failure_context = "Azure Monitoring Server connection"
        processor.start_monitoring()

        processing_log("[READY] All initial checks completed successfully.")
        processing_log("[MONITORING] Resource monitoring started.")

        camera_manager.start_processing()
        processing_log("[PROCESSING] Image processing started.")

        failure_context = "frame processing"
        while True:
            frame_data = camera_manager.get_frame(timeout=0.5)
            if frame_data is None:
                continue

            camera_id, frame, capture_datetime = frame_data
            processor.process_frame(
                camera_id=camera_id,
                frame=frame,
                capture_datetime=capture_datetime,
            )

    except KeyboardInterrupt:
        processing_log("[INFO] CTRL+C received. Shutting down...")
    except Exception as error:
        processing_log(f"[ERROR] {failure_context} failed: {error}")
        exit_code = 1
    finally:
        try:
            if camera_manager is not None:
                camera_manager.stop()
        finally:
            if processor is not None:
                processor.close()
            elif client is not None:
                client.close()

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
