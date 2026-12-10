
import socket
import struct
import json
import time
import threading

from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO

from config.network_config import (
    SERVER_BIND_HOST,
    SERVER_PORT,
    MONITOR_PORT
)

from monitor_resources import ResourceMonitor


# ==========================================
# SERVER CONFIGURATION
# ==========================================

MAX_HEADER_SIZE = 64 * 1024
MAX_IMAGE_SIZE = 10 * 1024 * 1024

MODEL_PATH = Path(__file__).resolve().parent / "yolov8n.pt"

stop_event = threading.Event()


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
# IMAGE CLIENT HANDLING
# ==========================================

def handle_client(connection, address, model, model_lock):

    client_address = f"{address[0]}:{address[1]}"

    try:

        while not stop_event.is_set():

            # Receive image metadata.
            metadata = receive_message(connection)

            if not isinstance(metadata, dict):
                raise ValueError("Invalid metadata format.")

            image_name = metadata.get("image_name")
            image_size = metadata.get("image_size")

            if not isinstance(image_name, str) or not image_name:
                raise ValueError("Invalid image name.")

            if (
                not isinstance(image_size, int)
                or isinstance(image_size, bool)
                or not 0 < image_size <= MAX_IMAGE_SIZE
            ):
                raise ValueError("Invalid image size.")

            # Receive image bytes.
            image_bytes = recv_exact(
                connection,
                image_size
            )

            # Run YOLO.
            with model_lock:

                people_count, processing_time = process_image(
                    image_bytes,
                    model
                )

            # Prepare response.
            response = {
                "image_name": image_name,
                "people_count": people_count,
                "processing_time_seconds": round(
                    processing_time,
                    6
                )
            }

            send_response(connection, response)

            # Display image processing result.
            print(
                f"[RESULT] {image_name} | "
                f"People: {people_count} | "
                f"YOLO: {processing_time:.3f}s",
                flush=True
            )

    except (ConnectionError, ConnectionResetError):

        pass

    except (ValueError, json.JSONDecodeError) as error:

        print(
            f"[IMAGE ERROR] {client_address} | {error}",
            flush=True
        )

    except OSError as error:

        if not stop_event.is_set():

            print(
                f"[IMAGE NETWORK ERROR] {client_address} | {error}",
                flush=True
            )

    except Exception as error:

        print(
            f"[IMAGE PROCESSING ERROR] {client_address} | {error}",
            flush=True
        )

    finally:

        try:
            connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

        connection.close()

        if not stop_event.is_set():

            print(
                f"[CLIENT DISCONNECTED] {client_address}",
                flush=True
            )

            print(
                "[STATUS] Waiting for the next client...",
                flush=True
            )


# ==========================================
# MONITOR CLIENT HANDLING
# ==========================================

def handle_monitor_client(connection, address):
    """
    Run resource monitoring in the background.
    No periodic monitoring messages are printed.
    """

    monitor = ResourceMonitor(connection, interval=3.0)

    try:

        monitor.start()

        if monitor.thread is not None:
            monitor.thread.join()

    except Exception:

        pass

    finally:

        monitor.stop()
        connection.close()


# ==========================================
# MONITOR SERVER
# ==========================================

def monitor_server(monitor_socket):

    while not stop_event.is_set():

        try:

            connection, address = monitor_socket.accept()

            if stop_event.is_set():
                connection.close()
                break

            monitor_thread = threading.Thread(
                target=handle_monitor_client,
                args=(connection, address),
                daemon=True,
                name="SLS-Monitor-Connection"
            )

            monitor_thread.start()

        except OSError:

            if not stop_event.is_set():
                print("[SERVER ERROR] Monitoring socket error.")

            break


# ==========================================
# SOCKET CREATION
# ==========================================

def create_server_socket(port):

    server = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    server.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

    server.bind((SERVER_BIND_HOST, port))

    server.listen(5)

    return server


# ==========================================
# SERVER MAIN
# ==========================================

def main():

    print("=" * 55)
    print("          SMART LIGHTING SYSTEM")
    print("              CLOUD SERVER")
    print("=" * 55)

    image_server = None
    monitor_listener = None

    # ======================================
    # LOAD YOLO MODEL
    # ======================================

    print("[STARTUP] Loading YOLO model...")

    model = YOLO(str(MODEL_PATH))

    print("[READY] YOLO model loaded successfully.")

    model_lock = threading.Lock()

    try:

        # ==================================
        # START IMAGE SERVER
        # ==================================

        image_server = create_server_socket(SERVER_PORT)

        print(
            f"[IMAGE LISTENING] "
            f"{SERVER_BIND_HOST}:{SERVER_PORT}"
        )

        # ==================================
        # START MONITOR SERVER
        # ==================================

        monitor_listener = create_server_socket(MONITOR_PORT)

        monitor_thread = threading.Thread(
            target=monitor_server,
            args=(monitor_listener,),
            daemon=True,
            name="SLS-Monitor-Server"
        )

        monitor_thread.start()

        print(
            f"[MONITOR LISTENING] "
            f"{SERVER_BIND_HOST}:{MONITOR_PORT}"
        )

        # ==================================
        # SERVER STATUS
        # ==================================

        print("[STATUS] Waiting for client connections...")
        print("[INFO] Press CTRL+C to stop the server.")
        print("-" * 55)

        # ==================================
        # ACCEPT IMAGE CLIENTS
        # ==================================

        while not stop_event.is_set():

            connection, address = image_server.accept()

            if stop_event.is_set():
                connection.close()
                break

            print(
                f"[CLIENT CONNECTED] {address[0]}:{address[1]}",
                flush=True
            )

            client_thread = threading.Thread(
                target=handle_client,
                args=(
                    connection,
                    address,
                    model,
                    model_lock
                ),
                daemon=True,
                name="SLS-Image-Client"
            )

            client_thread.start()

    except KeyboardInterrupt:

        print("\n[SHUTDOWN] Server stopped by user.")

    except OSError as error:

        if not stop_event.is_set():
            print(f"[SERVER ERROR] {error}")

    finally:

        stop_event.set()

        if image_server is not None:
            image_server.close()

        if monitor_listener is not None:
            monitor_listener.close()

        print("[SHUTDOWN] Server sockets closed.")
        print("[SHUTDOWN] Cloud server stopped.")


if __name__ == "__main__":
    main()
