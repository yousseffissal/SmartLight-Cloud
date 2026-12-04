import socket
import struct
import json
import time

from pathlib import Path
from datetime import datetime

import cv2

from config.network_config import SERVER_HOST, SERVER_PORT


# ==========================================
# CLIENT CONFIGURATION
# ==========================================

MAX_HEADER_SIZE = 64 * 1024
MAX_IMAGE_SIZE = 10 * 1024 * 1024

JPEG_QUALITY = 90


# ==========================================
# NETWORK HELPERS
# ==========================================

def recv_exact(connection, size):
    """Receive exactly the requested number of bytes."""

    data = bytearray()

    while len(data) < size:

        packet = connection.recv(size - len(data))

        if not packet:
            raise ConnectionError("Server disconnected.")

        data.extend(packet)

    return bytes(data)


def receive_response(connection):
    """Receive a length-prefixed JSON response."""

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

    def __init__(self, host=SERVER_HOST, port=SERVER_PORT):

        self.host = host
        self.port = port
        self.connection = None

    def connect(self):
        """Connect to the SLS server."""

        print(
            f"[CONNECTING] Server: "
            f"{self.host}:{self.port}"
        )

        self.connection = socket.create_connection(
            (self.host, self.port),
            timeout=15
        )

        # Allow sufficient time for YOLO processing
        self.connection.settimeout(120)

        print("[CONNECTED] Successfully connected to server.")

    def process_frame(self, frame, image_name, capture_datetime):
        """Encode, send, and receive the result of one frame."""

        if self.connection is None:
            raise ConnectionError("Client is not connected.")

        # Encode image in memory as JPEG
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

        # Prepare metadata
        metadata = {
            "image_name": image_name,
            "capture_datetime": capture_datetime,
            "image_size": len(image_bytes)
        }

        metadata_bytes = json.dumps(metadata).encode("utf-8")

        if len(metadata_bytes) > MAX_HEADER_SIZE:
            raise ValueError("Metadata is too large.")

        # Measure network round-trip time
        start_time = time.perf_counter()

        # Send metadata length
        self.connection.sendall(
            struct.pack("!I", len(metadata_bytes))
        )

        # Send metadata
        self.connection.sendall(metadata_bytes)

        # Send JPEG bytes
        self.connection.sendall(image_bytes)

        # Receive server response
        response = receive_response(self.connection)

        round_trip_time = time.perf_counter() - start_time

        # Validate response
        if response.get("image_name") != image_name:
            raise ValueError(
                "Response image name does not match."
            )

        people_count = response.get("people_count")
        processing_time = response.get("processing_time_seconds")

        if not isinstance(people_count, int) or people_count < 0:
            raise ValueError(
                "Invalid people count in response."
            )

        if not isinstance(processing_time, (int, float)):
            raise ValueError(
                "Invalid processing time in response."
            )

        # Return all numerical results
        return {
            "image_name": image_name,
            "capture_datetime": capture_datetime,
            "people_count": people_count,
            "processing_time_seconds": processing_time,
            "round_trip_time_seconds": round_trip_time
        }

    def close(self):
        """Close the connection safely."""

        if self.connection is not None:

            self.connection.close()
            self.connection = None

            print("[DISCONNECTED] Client connection closed.")


# ==========================================
# LOCAL CONNECTION TEST
# ==========================================

def main():

    print("=" * 55)
    print("          SMART LIGHTING SYSTEM")
    print("              CLOUD CLIENT")
    print("=" * 55)

    client = SLSClient()

    # Existing sample image used only for testing
    project_dir = Path(__file__).resolve().parent.parent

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

        capture_datetime = datetime.now().isoformat(
            timespec="seconds"
        )

        image_name = "local_test.png"

        print(f"[TEST] Image: {test_image_path.name}")

        print(
            f"[TEST] Resolution: "
            f"{frame.shape[1]}x{frame.shape[0]}"
        )

        client.connect()

        result = client.process_frame(
            frame=frame,
            image_name=image_name,
            capture_datetime=capture_datetime
        )

        print("-" * 55)

        print(
            f"[RESULT] {result['capture_datetime']} | "
            f"People: {result['people_count']} | "
            f"YOLO: {result['processing_time_seconds']:.3f}s | "
            f"Round trip: {result['round_trip_time_seconds']:.3f}s"
        )

        print("-" * 55)

        print("[SUCCESS] Client-server test completed.")

    except Exception as error:

        print(f"[ERROR] {error}")

    finally:

        client.close()


if __name__ == "__main__":
    main()
