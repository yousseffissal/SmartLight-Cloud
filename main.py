import sys
import os

from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = PROJECT_DIR / "scripts"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


from scripts.camera_manager import CameraManager, SimulatedCameraManager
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
        load_test = os.getenv("SLS_LOAD_TEST", "false").lower() == "true"
        if load_test:
            camera_manager = SimulatedCameraManager(
                cameras=CAMERAS,
                image_path=os.getenv("SLS_TEST_IMAGE", str(PROJECT_DIR / "material" / "image.png")),
                duration=float(os.getenv("SLS_TEST_DURATION", "300")),
                width=int(os.getenv("SLS_TEST_WIDTH", "1280")),
                height=int(os.getenv("SLS_TEST_HEIGHT", "720"))
            )
            if any((PROJECT_DIR / "results" / name).is_file()
                   and (PROJECT_DIR / "results" / name).stat().st_size
                   for name in ("people_count.csv", "resource_usage.csv")):
                raise RuntimeError("Archive previous results before starting the benchmark.")
        else:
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
            if load_test and camera_manager.finished.is_set() and camera_manager.frame_queue.empty():
                if camera_manager.test_error is not None:
                    raise RuntimeError("Benchmark generator failed") from camera_manager.test_error
                break
            frame_data = camera_manager.get_frame(timeout=0.5)
            if frame_data is None:
                continue

            camera_id, frame, capture_datetime = frame_data
            processor.submit_frame(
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
                if isinstance(camera_manager, SimulatedCameraManager):
                    camera_manager.print_test_summary(processor.benchmark_results())
            elif client is not None:
                client.close()

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
