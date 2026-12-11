
import threading
import time

import cv2

from queue import Queue, Empty, Full
from datetime import datetime

from camera_source import open_camera_stream
from config.camera_registry import CAMERAS
from scripts.terminal_output import camera_log


# Live preview refresh rate: approximately 30 FPS.
PREVIEW_INTERVAL = 1 / 30
PREVIEW_SIZE = (480, 270)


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

        self.stop_event = threading.Event()

        self.camera_events = {}
        self.threads = {}

        self.camera_configs = {
            camera["camera_id"]: camera
            for camera in self.cameras
        }

        self.lock = threading.Lock()

        self.camera_status = {
            camera_id: "STOPPED"
            for camera_id in self.camera_configs
        }

        self.camera_active = {
            camera_id: False
            for camera_id in self.camera_configs
        }

        self.preview_size = PREVIEW_SIZE
        self.latest_preview_frames = {}
        self.latest_preview_sequences = {
            camera_id: 0
            for camera_id in self.camera_configs
        }

        # Latest source frames retained for compatibility with existing callers.
        self.latest_frames = {}

    @staticmethod
    def prepare_preview_frame(frame):

        target_width, target_height = PREVIEW_SIZE
        height, width = frame.shape[:2]

        if width * target_height > height * target_width:
            crop_width = max(1, height * target_width // target_height)
            left = (width - crop_width) // 2
            frame = frame[:, left:left + crop_width]
        else:
            crop_height = max(1, width * target_height // target_width)
            top = (height - crop_height) // 2
            frame = frame[top:top + crop_height, :]

        frame = cv2.resize(
            frame,
            PREVIEW_SIZE,
            interpolation=cv2.INTER_AREA
        )

        return cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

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
            camera_log(f"[ERROR] Unknown camera: {camera_id}")
            return

        if self.stop_event.is_set():
            camera_log("[ERROR] Camera manager is shutting down.")
            return

        old_thread = self.threads.get(camera_id)

        if old_thread is not None and old_thread.is_alive():
            camera_log(f"[INFO] Camera: {camera_id} is already active.")
            return

        camera_event = threading.Event()
        self.camera_events[camera_id] = camera_event

        with self.lock:
            self.camera_status[camera_id] = "CONNECTING"
            self.camera_active[camera_id] = True
            self.latest_frames.pop(camera_id, None)
            self.latest_preview_frames.pop(camera_id, None)

        camera_log(
            f"[INFO] Camera: {camera_id} | Opening connection."
        )
        camera_log(
            f"[INFO] Camera: {camera_id} | Status: CONNECTING"
        )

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

    # ==========================================
    # CAMERA WORKER
    # ==========================================

    def camera_worker(self, camera_config, camera_event):

        camera_id = camera_config["camera_id"]
        capture_interval = camera_config["capture_interval"]

        cap = None
        camera_error = False

        try:

            cap = open_camera_stream(camera_config)

            if self.stop_event.is_set() or camera_event.is_set():
                return

            self.set_camera_status(camera_id, "RUNNING")

            camera_log(
                f"[INFO] Camera: {camera_id} | Status: RUNNING"
            )

            next_capture_time = time.monotonic()
            next_preview_time = 0

            while (
                not self.stop_event.is_set()
                and not camera_event.is_set()
            ):

                # Read the next frame from the original video stream.
                ret, frame = cap.read()

                if not ret:

                    if not camera_event.is_set():
                        raise RuntimeError(
                            "Unable to read video frame."
                        )

                    break

                current_time = time.monotonic()

                # ----------------------------------
                # CONTINUOUS LIVE VIDEO PREVIEW
                # ----------------------------------

                if current_time >= next_preview_time:

                    preview_frame = self.prepare_preview_frame(frame)

                    with self.lock:
                        self.latest_frames[camera_id] = frame.copy()
                        self.latest_preview_frames[camera_id] = preview_frame
                        self.latest_preview_sequences[camera_id] += 1

                    next_preview_time = (
                        current_time + PREVIEW_INTERVAL
                    )

                # ----------------------------------
                # FRAME CAPTURE FOR AZURE PROCESSING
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

                        camera_log(
                            f"[WARNING] {camera_id} frame queue is full; "
                            "frame skipped."
                        )

                    next_capture_time = (
                        current_time + capture_interval
                    )

        except Exception as error:

            camera_error = True

            if not camera_event.is_set():
                camera_log(
                    f"[ERROR] Camera: {camera_id} | Connection failed: {error}"
                )

        finally:

            if cap is not None:
                cap.release()

            with self.lock:

                self.latest_frames.pop(camera_id, None)
                self.latest_preview_frames.pop(camera_id, None)

                if camera_error:
                    self.camera_status[camera_id] = "ERROR"
                else:
                    self.camera_status[camera_id] = "STOPPED"

                self.camera_active[camera_id] = False

            if camera_event.is_set() and not self.stop_event.is_set():
                camera_log(
                    f"[INFO] Camera: {camera_id} | Stopped by user."
                )

            if camera_error:
                camera_log(
                    f"[ERROR] Camera: {camera_id} | Status: ERROR"
                )
            else:
                camera_log(
                    f"[INFO] Camera: {camera_id} | Status: STOPPED"
                )

    # ==========================================
    # START ALL CAMERAS
    # ==========================================

    def start(self):

        if self.stop_event.is_set():
            camera_log("[ERROR] Camera manager has been shut down.")
            return

        camera_log(
            f"[INFO] Starting all cameras ({len(self.cameras)} configured)."
        )

        for camera in self.cameras:
            self.start_camera(camera["camera_id"])

        camera_log("[INFO] Start requests sent to all cameras.")

    # ==========================================
    # STOP ONE CAMERA
    # ==========================================

    def stop_camera(self, camera_id):

        if camera_id not in self.camera_configs:
            camera_log(f"[ERROR] Unknown camera: {camera_id}")
            return

        thread = self.threads.get(camera_id)

        if thread is None or not thread.is_alive():

            self.set_camera_status(camera_id, "STOPPED")

            with self.lock:
                self.latest_frames.pop(camera_id, None)
                self.latest_preview_frames.pop(camera_id, None)

            camera_log(
                f"[INFO] Camera: {camera_id} | Stopped by user."
            )
            camera_log(
                f"[INFO] Camera: {camera_id} | Status: STOPPED"
            )
            return

        camera_event = self.camera_events.get(camera_id)

        if camera_event is not None:
            camera_event.set()

        self.set_camera_status(camera_id, "STOPPING")

        thread.join(timeout=5)

        if thread.is_alive():

            camera_log(
                f"[WARNING] {camera_id} is still closing; "
                "wait before restarting it."
            )

            return

    # ==========================================
    # STOP ALL CAMERAS
    # ==========================================

    def stop_all(self):

        camera_log("[INFO] Stopping all cameras.")

        for camera_id in self.camera_configs:

            camera_event = self.camera_events.get(camera_id)
            thread = self.threads.get(camera_id)

            if (
                camera_event is not None
                and thread is not None
                and thread.is_alive()
            ):
                camera_event.set()

        for thread in self.threads.values():
            thread.join(timeout=5)

        for camera_id in self.camera_configs:

            thread = self.threads.get(camera_id)

            if thread is None or not thread.is_alive():

                self.set_camera_status(camera_id, "STOPPED")

                with self.lock:
                    self.latest_frames.pop(camera_id, None)
                    self.latest_preview_frames.pop(camera_id, None)

            else:

                camera_log(
                    f"[WARNING] {camera_id} is still closing."
                )

        camera_log("[INFO] All cameras stopped by user.")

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

    def get_latest_preview(self, camera_id):

        with self.lock:

            frame = self.latest_preview_frames.get(camera_id)

            if frame is None:
                return None

            return (
                self.latest_preview_sequences[camera_id],
                frame.copy()
            )

    # ==========================================
    # GET CAMERA STATUS
    # ==========================================

    def get_status(self, camera_id):

        with self.lock:
            return self.camera_status.get(
                camera_id,
                "UNKNOWN"
            )

    def get_statuses(self):

        with self.lock:
            return self.camera_status.copy()

    # ==========================================
    # DISPLAY CAMERA STATUS
    # ==========================================

    def show_status(self):

        camera_log("[INFO] Camera statuses:")

        for camera_id in self.camera_configs:

            status = self.get_status(camera_id)
            camera_log(f"[INFO] Camera: {camera_id} | Status: {status}")

    # ==========================================
    # GLOBAL SHUTDOWN
    # ==========================================

    def stop(self):

        self.stop_event.set()
        self.stop_all()
