
import socket
import struct
import json
import time
import threading
import csv
import sys

from pathlib import Path
from datetime import datetime

import cv2

from config.network_config import (
    SERVER_HOST,
    SERVER_PORT,
    MONITOR_PORT
)

PROJECT_DIR = Path(__file__).resolve().parents[1]
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from scripts.terminal_output import processing_log


# ==========================================
# CLIENT CONFIGURATION
# ==========================================

MAX_HEADER_SIZE = 64 * 1024
MAX_IMAGE_SIZE = 10 * 1024 * 1024

JPEG_QUALITY = 90

MONITOR_CSV_PATH = (
    Path(__file__).resolve().parents[1]
    / "results"
    / "resource_usage.csv"
)

MONITOR_CSV_FIELDS = [
    "timestamp",
    "process_name",
    "pid",
    "process_cpu_percent",
    "process_ram_mb",
    "system_cpu_percent",
    "system_ram_mb",
    "system_ram_percent",
    "network_received_mb",
    "network_sent_mb",
    "download_speed_mbps",
    "upload_speed_mbps",
    "elapsed_seconds"
]


# ==========================================
# TERMINAL DISPLAY
# ==========================================

def print_banner():

    print("\n" + "=" * 75)
    print("                    SMART LIGHTING SYSTEM")
    print("                         CLOUD CLIENT")
    print("=" * 75)


def print_section(title):

    print("\n" + "-" * 75)
    print(f"  {title}")
    print("-" * 75)


# ==========================================
# NETWORK HELPERS
# ==========================================

def recv_exact(connection, size):

    data = bytearray()

    while len(data) < size:

        packet = connection.recv(size - len(data))

        if not packet:
            raise ConnectionError("Server disconnected.")

        data.extend(packet)

    return bytes(data)


def receive_response(connection):

    raw_length = recv_exact(connection, 4)

    response_length = struct.unpack("!I", raw_length)[0]

    if response_length <= 0 or response_length > MAX_HEADER_SIZE:
        raise ValueError("Invalid response size.")

    response_data = recv_exact(
        connection,
        response_length
    )

    return json.loads(response_data.decode("utf-8"))


# ==========================================
# SLS CLIENT
# ==========================================

class SLSClient:

    def __init__(self, host=SERVER_HOST, port=SERVER_PORT, quiet=False):

        self.host = host
        self.quiet = quiet
        self.port = port

        self.connection = None

        self.monitor_connection = None
        self.monitor_thread = None
        self.monitor_stop_event = threading.Event()

        self.monitor_csv_lock = threading.Lock()

    # ======================================
    # IMAGE SERVER CONNECTION
    # ======================================

    def connect(self):

        if not self.quiet:
            processing_log(
                "[CONNECTION] Connecting to Azure Image Processing Server..."
            )
            processing_log(
                f"[CONNECTING] Server Address: {self.host}:{self.port}"
            )
            processing_log("[STATUS] Attempting to establish connection...")

        self.connection = socket.create_connection(
            (self.host, self.port),
            timeout=15
        )

        self.connection.settimeout(120)

        if not self.quiet:
            processing_log(
                "[CONNECTED] Successfully connected to Azure Image Processing Server."
            )

    # ======================================
    # MONITOR SERVER CONNECTION
    # ======================================

    def connect_monitor(self):

        if self.monitor_connection is not None:
            raise RuntimeError(
                "Monitoring server connection is already open."
            )

        processing_log("")
        processing_log("-" * 55)
        processing_log(
            "[CONNECTION] Connecting to Azure Monitoring Server..."
        )
        processing_log(
            f"[CONNECTING] Server Address: {self.host}:{MONITOR_PORT}"
        )
        processing_log("[STATUS] Attempting to establish connection...")

        self.monitor_connection = socket.create_connection(
            (self.host, MONITOR_PORT),
            timeout=15
        )

        self.monitor_connection.settimeout(2)

        self.monitor_stop_event.clear()

        self.monitor_thread = threading.Thread(
            target=self.receive_monitor_data,
            daemon=True,
            name="SLS-Monitor-Receiver"
        )

        self.monitor_thread.start()

        processing_log(
            "[CONNECTED] Successfully connected to Azure Monitoring Server."
        )
        processing_log("")
        processing_log("-" * 55)
        processing_log(
            "[READY] All server connections established successfully."
        )

    # ======================================
    # SAVE RESOURCE MEASUREMENTS
    # ======================================

    def save_monitor_data(self, measurement):

        MONITOR_CSV_PATH.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with self.monitor_csv_lock:

            file_exists = (
                MONITOR_CSV_PATH.exists()
                and MONITOR_CSV_PATH.stat().st_size > 0
            )

            with open(
                MONITOR_CSV_PATH,
                mode="a",
                newline="",
                encoding="utf-8"
            ) as csv_file:

                writer = csv.DictWriter(
                    csv_file,
                    fieldnames=MONITOR_CSV_FIELDS,
                    extrasaction="ignore"
                )

                if not file_exists:
                    writer.writeheader()

                writer.writerow(measurement)

    # ======================================
    # RECEIVE RESOURCE MEASUREMENTS
    # ======================================

    def receive_monitor_data(self):

        buffer = b""

        try:

            while not self.monitor_stop_event.is_set():

                try:

                    data = self.monitor_connection.recv(4096)

                except socket.timeout:

                    continue

                if not data:
                    raise ConnectionError(
                        "Monitor server disconnected."
                    )

                buffer += data

                while b"\n" in buffer:

                    line, buffer = buffer.split(b"\n", 1)

                    if not line.strip():
                        continue

                    try:

                        measurement = json.loads(
                            line.decode("utf-8")
                        )

                        if isinstance(measurement, dict):
                            self.save_monitor_data(measurement)

                    except (json.JSONDecodeError, ValueError, OSError):
                        continue

        except (ConnectionError, OSError):

            if not self.monitor_stop_event.is_set():
                processing_log(
                    "[WARNING] Resource monitoring connection interrupted."
                )

    # ======================================
    # PROCESS FRAME
    # ======================================

    def process_frame(
        self,
        frame,
        image_name,
        capture_datetime,
        camera_id="camera_01"
    ):

        if self.connection is None:
            raise ConnectionError("Client is not connected.")

        # Benchmark frames are already encoded. Live images are unchanged.
        if isinstance(frame, bytes):
            image_bytes = frame
        else:
            # Encode image.
            success, encoded_image = cv2.imencode(
                ".jpg",
                frame,
                [
                    cv2.IMWRITE_JPEG_QUALITY,
                    JPEG_QUALITY
                ]
            )

            if not success:
                raise ValueError("Could not encode image.")

            image_bytes = encoded_image.tobytes()

        if not image_bytes or len(image_bytes) > MAX_IMAGE_SIZE:
            raise ValueError("Invalid or oversized image.")

        # Prepare metadata.
        metadata = {
            "camera_id": camera_id,
            "image_name": image_name,
            "capture_datetime": capture_datetime,
            "image_size": len(image_bytes)
        }

        metadata_bytes = json.dumps(metadata).encode("utf-8")

        if len(metadata_bytes) > MAX_HEADER_SIZE:
            raise ValueError("Metadata is too large.")

        # Send image and receive result.
        start_time = time.perf_counter()

        self.connection.sendall(
            struct.pack("!I", len(metadata_bytes))
        )

        self.connection.sendall(metadata_bytes)

        self.connection.sendall(image_bytes)

        response = receive_response(self.connection)

        round_trip_time = time.perf_counter() - start_time

        # Validate response.
        if response.get("camera_id") != camera_id:
            raise ValueError("Response camera ID does not match.")

        if response.get("image_name") != image_name:
            raise ValueError("Response image name does not match.")

        people_count = response.get("people_count")
        processing_time = response.get("processing_time_seconds")

        if (
            not isinstance(people_count, int)
            or isinstance(people_count, bool)
            or people_count < 0
        ):
            raise ValueError("Invalid people count in response.")

        if (
            not isinstance(processing_time, (int, float))
            or isinstance(processing_time, bool)
            or processing_time < 0
        ):
            raise ValueError("Invalid processing time in response.")

        return {
            "camera_id": camera_id,
            "image_name": image_name,
            "capture_datetime": capture_datetime,
            "people_count": people_count,
            "processing_time_seconds": processing_time,
            "round_trip_time_seconds": round_trip_time
        }

    # ======================================
    # CLOSE CONNECTIONS
    # ======================================

    def close(self):

        self.monitor_stop_event.set()

        if self.monitor_connection is not None:

            try:
                self.monitor_connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

            self.monitor_connection.close()
            self.monitor_connection = None
            processing_log(
                "[DISCONNECTED] Azure Monitoring Server connection closed."
            )

        if self.monitor_thread is not None:

            self.monitor_thread.join(timeout=3)
            self.monitor_thread = None

        self.close_image()

    def close_image(self):

        # Preserve the monitoring connection when an image request fails.
        if self.connection is not None:

            try:
                self.connection.close()
            finally:
                self.connection = None

            if not self.quiet:
                processing_log(
                    "[DISCONNECTED] Azure Image Processing Server connection closed."
                )


# ==========================================
# LOCAL CONNECTION TEST
# ==========================================

def main():

    print_banner()

    client = SLSClient()

    project_dir = Path(__file__).resolve().parents[1]

    test_image_path = (
        project_dir / "material" / "image.png"
    )

    try:

        if not test_image_path.exists():

            raise FileNotFoundError(
                f"Test image not found: {test_image_path}"
            )

        frame = cv2.imread(str(test_image_path))

        if frame is None:
            raise ValueError("Could not read the test image.")

        capture_datetime = datetime.now().astimezone().isoformat(
            timespec="seconds"
        )

        image_name = "local_test.png"

        print_section("TEST IMAGE")

        print(f"  Image      : {test_image_path.name}")
        print(
            f"  Resolution : "
            f"{frame.shape[1]}x{frame.shape[0]}"
        )

        client.connect()

        result = client.process_frame(
            frame=frame,
            image_name=image_name,
            capture_datetime=capture_datetime,
            camera_id="camera_test"
        )

        print_section("TEST SUMMARY")

        print(f"  Camera       : {result['camera_id']}")
        print(f"  People       : {result['people_count']}")
        print(
            f"  YOLO Time    : "
            f"{result['processing_time_seconds']:.3f}s"
        )
        print(
            f"  Round Trip   : "
            f"{result['round_trip_time_seconds']:.3f}s"
        )

        print("\n[SUCCESS] Client-server test completed.")

    except Exception as error:

        print(f"\n[ERROR] {error}")

    finally:

        client.close()


if __name__ == "__main__":
    main()
