
import threading
import time

from queue import Queue, Empty, Full
from datetime import datetime

from camera_source import open_camera_stream
from config.camera_registry import CAMERAS


# Maximum preview refresh rate: 10 FPS.
PREVIEW_INTERVAL = 0.1


class CameraManager:

    def __init__(self, cameras=None, queue_size=None):

        self.cameras = CAMERAS if cameras is None else cameras

        if not self.cameras:
            raise ValueError("At least one camera must be configured.")

        camera_ids = [
            camera["camera_id"]
            for camera in self.cameras
        ]

        if len(camera_ids) != len(set(camera_ids)):
            raise ValueError("Camera IDs must be unique.")

        for camera in self.cameras:

            if camera["capture_interval"] <= 0:
                raise ValueError(
                    f"{camera['camera_id']}: "
                    "Capture interval must be positive."
                )

        if queue_size is None:
            queue_size = len(self.cameras) * 2

        self.frame_queue = Queue(maxsize=queue_size)

        # Global shutdown event.
        self.stop_event = threading.Event()

        # Independent event for each camera.
        self.camera_events = {}

        # Camera worker threads.
        self.threads = {}

        # Camera configurations.
        self.camera_configs = {
            camera["camera_id"]: camera
            for camera in self.cameras
        }

        # Shared camera information.
        self.lock = threading.Lock()

        # Camera states.
        self.camera_status = {
            camera_id: "STOPPED"
            for camera_id in self.camera_configs
        }

        # Backward-compatible active status.
        self.camera_active = {
            camera_id: False
            for camera_id in self.camera_configs
        }

        # Latest frames used by the GUI.
        self.latest_frames = {}

    # ==========================================
    # UPDATE CAMERA STATUS
    # ==========================================

    def set_camera_status(self, camera_id, status):

        with self.lock:

            self.camera_status[camera_id] = status

            self.camera_active[camera_id] = (
                status in {"CONNECTING", "RUNNING"}
            )

    # ==========================================
    # START ONE CAMERA
    # ==========================================

    def start_camera(self, camera_id):

        if camera_id not in self.camera_configs:
            print(f"[ERROR] Unknown camera: {camera_id}")
            return

        if self.stop_event.is_set():
            print("[ERROR] Camera manager is shutting down.")
            return

        old_thread = self.threads.get(camera_id)

        if old_thread is not None and old_thread.is_alive():
            print(f"[INFO] {camera_id} is already active.")
            return

        camera_event = threading.Event()

        self.camera_events[camera_id] = camera_event

        with self.lock:
            self.camera_status[camera_id] = "CONNECTING"
            self.camera_active[camera_id] = True
            self.latest_frames.pop(camera_id, None)

        thread = threading.Thread(
            target=self.camera_worker,
            args=(
                self.camera_configs[camera_id],
                camera_event
            ),
            daemon=True,
            name=f"SLS-{camera_id}"
        )

        self.threads[camera_id] = thread

        thread.start()

        print(f"[INFO] {camera_id} connection requested.")

    # ==========================================
    # CAMERA WORKER
    # ==========================================

    def camera_worker(self, camera_config, camera_event):

        camera_id = camera_config["camera_id"]
        capture_interval = camera_config["capture_interval"]

        cap = None
        camera_error = False

        try:

            print(f"[{camera_id}] Opening camera connection...")

            cap = open_camera_stream(camera_config)

            if self.stop_event.is_set() or camera_event.is_set():
                return

            self.set_camera_status(camera_id, "RUNNING")

            print(f"[{camera_id}] Camera connected successfully.")

            next_capture_time = time.monotonic()
            next_preview_time = 0

            while (
                not self.stop_event.is_set()
                and not camera_event.is_set()
            ):

                ret, frame = cap.read()

                if not ret:

                    if not camera_event.is_set():
                        raise RuntimeError("Unable to read video frame.")

                    break

                current_time = time.monotonic()

                # ----------------------------------
                # UPDATE LIVE PREVIEW
                # ----------------------------------

                if current_time >= next_preview_time:

                    with self.lock:
                        self.latest_frames[camera_id] = frame.copy()

                    next_preview_time = (
                        current_time + PREVIEW_INTERVAL
                    )

                # ----------------------------------
                # SEND FRAME TO PROCESSING QUEUE
                # ----------------------------------

                if current_time >= next_capture_time:

                    capture_datetime = datetime.now()

                    try:

                        self.frame_queue.put_nowait(
                            (
                                camera_id,
                                frame.copy(),
                                capture_datetime
                            )
                        )

                    except Full:

                        print(
                            f"[WARNING] {camera_id}: "
                            "Frame queue is full. Frame skipped."
                        )

                    next_capture_time = (
                        current_time + capture_interval
                    )

        except Exception as error:

            camera_error = True

            if not camera_event.is_set():
                print(f"[{camera_id}] ERROR: {error}")

        finally:

            if cap is not None:
                cap.release()

            with self.lock:

                self.latest_frames.pop(camera_id, None)

                if camera_error:
                    self.camera_status[camera_id] = "ERROR"

                else:
                    self.camera_status[camera_id] = "STOPPED"

                self.camera_active[camera_id] = False

            print(f"[{camera_id}] Camera connection closed.")

    # ==========================================
    # START ALL CAMERAS
    # ==========================================

    def start(self):

        if self.stop_event.is_set():
            print("[ERROR] Camera manager has been shut down.")
            return

        print(
            f"[INFO] Starting {len(self.cameras)} cameras..."
        )

        for camera in self.cameras:
            self.start_camera(camera["camera_id"])

    # ==========================================
    # STOP ONE CAMERA
    # ==========================================

    def stop_camera(self, camera_id):

        if camera_id not in self.camera_configs:
            print(f"[ERROR] Unknown camera: {camera_id}")
            return

        thread = self.threads.get(camera_id)

        if thread is None or not thread.is_alive():

            self.set_camera_status(camera_id, "STOPPED")

            with self.lock:
                self.latest_frames.pop(camera_id, None)

            print(f"[INFO] {camera_id} is already stopped.")
            return

        print(f"[INFO] Stopping {camera_id}...")

        camera_event = self.camera_events.get(camera_id)

        if camera_event is not None:
            camera_event.set()

        self.set_camera_status(camera_id, "STOPPING")

        thread.join(timeout=5)

        if thread.is_alive():

            print(
                f"[WARNING] {camera_id} is still closing. "
                "Please wait before restarting it."
            )

            return

        print(f"[INFO] {camera_id} stopped.")

    # ==========================================
    # STOP ALL CAMERAS
    # ==========================================

    def stop_all(self):

        print("[INFO] Stopping all cameras...")

        for camera_id in self.camera_configs:

            camera_event = self.camera_events.get(camera_id)

            if camera_event is not None:
                camera_event.set()

        for thread in self.threads.values():

            thread.join(timeout=5)

        for camera_id in self.camera_configs:

            thread = self.threads.get(camera_id)

            if thread is None or not thread.is_alive():

                self.set_camera_status(camera_id, "STOPPED")

                with self.lock:
                    self.latest_frames.pop(camera_id, None)

            else:

                print(
                    f"[WARNING] {camera_id} is still closing."
                )

        print("[INFO] Camera shutdown requested.")

    # ==========================================
    # GET NEXT FRAME FOR YOLO
    # ==========================================

    def get_frame(self, timeout=1):

        deadline = time.monotonic() + timeout

        while True:

            remaining = deadline - time.monotonic()

            if remaining <= 0:
                return None

            try:

                camera_id, frame, capture_datetime = (
                    self.frame_queue.get(timeout=remaining)
                )

            except Empty:
                return None

            with self.lock:
                is_running = (
                    self.camera_status.get(camera_id) == "RUNNING"
                )

            if not is_running:
                continue

            return camera_id, frame, capture_datetime

    # ==========================================
    # GET LATEST FRAME FOR GUI
    # ==========================================

    def get_latest_frame(self, camera_id):

        with self.lock:

            frame = self.latest_frames.get(camera_id)

            if frame is None:
                return None

            return frame.copy()

    # ==========================================
    # GET CAMERA STATUS
    # ==========================================

    def get_status(self, camera_id):

        with self.lock:
            return self.camera_status.get(
                camera_id,
                "UNKNOWN"
            )

    # ==========================================
    # DISPLAY CAMERA STATUS
    # ==========================================

    def show_status(self):

        print("\n========== CAMERA STATUS ==========")

        for camera_id in self.camera_configs:

            status = self.get_status(camera_id)

            print(f"{camera_id}: {status}")

        print("===================================\n")

    # ==========================================
    # GLOBAL SHUTDOWN
    # ==========================================

    def stop(self):

        self.stop_event.set()

        self.stop_all()
