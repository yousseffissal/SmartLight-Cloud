import socket
import struct
import json
import time
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO

from config.network_config import SERVER_HOST, SERVER_PORT


# ==========================================
# SERVER CONFIGURATION
# ==========================================

MAX_HEADER_SIZE = 64 * 1024
MAX_IMAGE_SIZE = 10 * 1024 * 1024

MODEL_PATH = Path(__file__).resolve().parent / "yolov8n.pt"


# ==========================================
# NETWORK HELPERS
# ==========================================

def recv_exact(connection, size):
    """Receive exactly the requested number of bytes."""

    data = bytearray()

    while len(data) < size:

        packet = connection.recv(size - len(data))

        if not packet:
            raise ConnectionError("Client disconnected.")

        data.extend(packet)

    return bytes(data)


def receive_message(connection):
    """Receive a length-prefixed JSON message."""

    raw_length = recv_exact(connection, 4)

    message_length = struct.unpack("!I", raw_length)[0]

    if message_length <= 0 or message_length > MAX_HEADER_SIZE:
        raise ValueError("Invalid metadata size.")

    message_data = recv_exact(connection, message_length)

    return json.loads(message_data.decode("utf-8"))


def send_response(connection, response):
    """Send a length-prefixed JSON response."""

    response_data = json.dumps(response).encode("utf-8")

    connection.sendall(
        struct.pack("!I", len(response_data))
    )

    connection.sendall(response_data)


# ==========================================
# IMAGE PROCESSING
# ==========================================

def process_image(image_bytes, model):
    """Decode and process an image without saving it."""

    image_array = np.frombuffer(
        image_bytes,
        dtype=np.uint8
    )

    frame = cv2.imdecode(
        image_array,
        cv2.IMREAD_COLOR
    )

    if frame is None:
        raise ValueError("Could not decode received image.")

    start_time = time.perf_counter()

    results = model.predict(
        source=frame,
        conf=0.5,
        classes=[0],
        verbose=False
    )

    processing_time = time.perf_counter() - start_time

    people_count = len(results[0].boxes)

    return people_count, processing_time


# ==========================================
# CLIENT HANDLING
# ==========================================

def handle_client(connection, address, model):

    print(
        f"[CONNECTED] Client: {address[0]}:{address[1]}"
    )

    try:

        while True:

            # Receive image metadata
            metadata = receive_message(connection)

            image_name = metadata.get("image_name")
            image_size = metadata.get("image_size")

            if not isinstance(image_name, str) or not image_name:
                raise ValueError("Invalid image name.")

            if (
                not isinstance(image_size, int)
                or not 0 < image_size <= MAX_IMAGE_SIZE
            ):
                raise ValueError("Invalid image size.")

            # Receive image bytes
            image_bytes = recv_exact(
                connection,
                image_size
            )

            # Run YOLO
            people_count, processing_time = process_image(
                image_bytes,
                model
            )

            # Prepare response
            response = {
                "image_name": image_name,
                "people_count": people_count,
                "processing_time_seconds": round(
                    processing_time,
                    6
                )
            }

            send_response(connection, response)

            print(
                f"[PROCESSED] {image_name} | "
                f"People: {people_count} | "
                f"YOLO: {processing_time:.3f}s"
            )

    except (ConnectionError, ConnectionResetError):

        print("[DISCONNECTED] Client connection closed.")

    except (ValueError, json.JSONDecodeError) as error:

        print(f"[ERROR] Invalid request: {error}")

    except OSError as error:

        print(f"[NETWORK ERROR] {error}")

    finally:

        connection.close()


# ==========================================
# SERVER MAIN
# ==========================================

def main():

    print("=" * 55)
    print("          SMART LIGHTING SYSTEM")
    print("              CLOUD SERVER")
    print("=" * 55)

    # Load YOLO once when the server starts
    print("[STARTUP] Loading YOLO model...")

    model = YOLO(str(MODEL_PATH))

    print("[READY] YOLO model loaded successfully.")

    # Create TCP server
    server = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    server.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

    try:

        server.bind((SERVER_HOST, SERVER_PORT))
        server.listen(5)

        print(
            f"[LISTENING] Address: "
            f"{SERVER_HOST}:{SERVER_PORT}"
        )

        print("[STATUS] Waiting for client connections...")
        print("[INFO] Press CTRL+C to stop the server.")
        print("-" * 55)

        while True:

            connection, address = server.accept()

            handle_client(
                connection,
                address,
                model
            )

            print("[STATUS] Waiting for next client...")

    except KeyboardInterrupt:

        print("\n[SHUTDOWN] Server stopped by user.")

    except OSError as error:

        print(f"[SERVER ERROR] {error}")

    finally:

        server.close()

        print("[SHUTDOWN] Server socket closed.")


if __name__ == "__main__":
    main()
