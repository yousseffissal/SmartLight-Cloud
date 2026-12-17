
import socket
import struct
import json
import time
import threading
import sys
import os
from urllib.parse import urlsplit

from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import requests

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

VISION_API_VERSION = "2024-02-01"
VISION_MIN_CONFIDENCE = 0.5

stop_event = threading.Event()
server_output_lock = threading.RLock()


# ==========================================
# TERMINAL DISPLAY
# ==========================================

def server_print(*args, **kwargs):

    with server_output_lock:
        print(*args, **kwargs)


def print_banner():

    with server_output_lock:
        print("=" * 75)
        print("                    SMART LIGHTING SYSTEM")
        print("                         CLOUD SERVER")
        print("=" * 75)


def print_section(title):

    with server_output_lock:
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
            raise ConnectionError("Client disconnected.")

        data.extend(packet)

    return bytes(data)


def receive_message(connection):

    raw_length = recv_exact(connection, 4)

    message_length = struct.unpack("!I", raw_length)[0]

    if message_length <= 0 or message_length > MAX_HEADER_SIZE:
        raise ValueError("Invalid metadata size.")

    message_data = recv_exact(connection, message_length)

    return json.loads(message_data.decode("utf-8"))


def send_response(connection, response):

    response_data = json.dumps(response).encode("utf-8")

    connection.sendall(
        struct.pack("!I", len(response_data))
    )

    connection.sendall(response_data)


# ==========================================
# IMAGE PROCESSING
# ==========================================

class VisionRequestError(RuntimeError):
    """A single image could not be processed by Azure Vision."""


def get_vision_config():

    endpoint = os.getenv("AZURE_VISION_ENDPOINT", "").strip().rstrip("/")
    key = os.getenv("AZURE_VISION_KEY", "").strip()

    if not endpoint or not key:
        raise ValueError(
            "Set AZURE_VISION_ENDPOINT and AZURE_VISION_KEY in the VM .env."
        )

    parsed = urlsplit(endpoint)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment:
        raise ValueError("AZURE_VISION_ENDPOINT must be the HTTPS resource endpoint.")

    return endpoint + "/computervision/imageanalysis:analyze", key


def process_image(image_bytes, session, vision_url, vision_key):

    start_time = time.perf_counter()

    try:
        response = session.post(
            vision_url,
            params={
                "api-version": VISION_API_VERSION,
                "features": "tags,people",
            },
            headers={
                "Ocp-Apim-Subscription-Key": vision_key,
                "Content-Type": "application/octet-stream",
            },
            data=image_bytes,
            timeout=(5, 30),
            allow_redirects=False,
        )
    except requests.RequestException:
        raise VisionRequestError("Azure Vision connection or timeout error.") from None

    processing_time = time.perf_counter() - start_time

    if response.status_code != 200:
        message = f"Azure Vision HTTP {response.status_code}"
        if response.status_code == 429:
            message += " (service quota exceeded)"
        raise VisionRequestError(message)

    try:
        data = response.json()
        people = data["peopleResult"]["values"]
        tags = data["tagsResult"]["values"]
        if not isinstance(people, list) or not isinstance(tags, list):
            raise ValueError("Invalid results")
        people_count = sum(
            1 for person in people
            if float(person["confidence"]) >= VISION_MIN_CONFIDENCE
        )
        resolution = (int(data["metadata"]["height"]), int(data["metadata"]["width"]))
        if min(resolution) <= 0:
            raise ValueError("Invalid image size")
    except (KeyError, TypeError, ValueError, OverflowError):
        raise VisionRequestError("Invalid Azure Vision response.") from None

    return people_count, processing_time, resolution, tags


# ==========================================
# IMAGE CLIENT HANDLING
# ==========================================

def handle_client(connection, address, vision_url, vision_key):

    client_address = f"{address[0]}:{address[1]}"

    server_print(
        f"\n[CLIENT CONNECTED] {client_address}",
        flush=True
    )

    session = requests.Session()

    try:

        while not stop_event.is_set():

            # Receive metadata.
            metadata = receive_message(connection)

            if not isinstance(metadata, dict):
                raise ValueError("Invalid metadata format.")

            camera_id = metadata.get("camera_id")
            image_name = metadata.get("image_name")
            image_size = metadata.get("image_size")
            capture_datetime = metadata.get("capture_datetime")

            if not isinstance(camera_id, str) or not camera_id:
                raise ValueError("Invalid camera ID.")

            if not isinstance(image_name, str) or not image_name:
                raise ValueError("Invalid image name.")

            if (
                not isinstance(image_size, int)
                or isinstance(image_size, bool)
                or not 0 < image_size <= MAX_IMAGE_SIZE
            ):
                raise ValueError("Invalid image size.")

            # Receive image.
            image_bytes = recv_exact(
                connection,
                image_size
            )

            # Send the original JPEG to Azure Vision.
            # HTTP sessions are independent; no local model lock is needed.
            try:
                people_count, processing_time, resolution, tags = process_image(
                    image_bytes, session, vision_url, vision_key
                )
            except VisionRequestError as error:
                server_print(
                    f"[IMAGE PROCESSING ERROR] {camera_id} | {error}",
                    flush=True
                )
                send_response(connection, {
                    "camera_id": camera_id,
                    "image_name": image_name,
                    "error": str(error),
                })
                continue

            # Prepare response.
            response = {
                "camera_id": camera_id,
                "image_name": image_name,
                "people_count": people_count,
                "tags": tags,
                "processing_time_seconds": round(
                    processing_time,
                    6
                )
            }

            send_response(connection, response)

            # Keep each result block intact when multiple clients are connected.
            with server_output_lock:
                print_section("IMAGE PROCESSING RESULT")

                print(f"  Camera ID       : {camera_id}")
                print(f"  Image           : {image_name}")
                print(f"  Capture Time    : {capture_datetime}")
                print(
                    f"  Resolution      : "
                    f"{resolution[1]}x{resolution[0]}"
                )
                print(f"  People Detected : {people_count}")
                print(f"  Vision Time     : {processing_time:.3f} seconds")
                print(f"  Client Address  : {client_address}")
                print(
                    "  Result Status   : SENT TO CLIENT",
                    flush=True
                )
                print("-" * 75, flush=True)

    except (ConnectionError, ConnectionResetError):

        pass

    except (ValueError, json.JSONDecodeError) as error:

        server_print(
            f"\n[IMAGE ERROR] {client_address} | {error}",
            flush=True
        )

    except OSError as error:

        if not stop_event.is_set():

            server_print(
                f"\n[IMAGE NETWORK ERROR] {client_address} | {error}",
                flush=True
            )

    except Exception as error:

        server_print(
            f"\n[IMAGE PROCESSING ERROR] {client_address} | {error}",
            flush=True
        )

    finally:

        session.close()

        try:
            connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

        connection.close()

        if not stop_event.is_set():

            server_print(
                f"\n[CLIENT DISCONNECTED] {client_address}",
                flush=True
            )


# ==========================================
# MONITOR CLIENT HANDLING
# ==========================================

def handle_monitor_client(connection, address):

    monitor = ResourceMonitor(connection, interval=3.0)

    try:

        monitor.start()

        if monitor.thread is not None:
            monitor.thread.join()

    except Exception as error:

        if not stop_event.is_set():
            server_print(f"[MONITOR ERROR] {error}", flush=True)

    finally:

        monitor.stop()
        connection.close()

        if not stop_event.is_set():
            server_print(
                f"[MONITOR DISCONNECTED] {address[0]}:{address[1]}",
                flush=True
            )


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

            server_print(
                f"[MONITOR CONNECTED] {address[0]}:{address[1]}",
                flush=True
            )

            monitor_thread = threading.Thread(
                target=handle_monitor_client,
                args=(connection, address),
                daemon=True,
                name="SLS-Monitor-Connection"
            )

            monitor_thread.start()

        except OSError:

            if not stop_event.is_set():
                server_print("[MONITOR SERVER ERROR] Socket error.")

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

    global stop_event

    stop_event.clear()

    print_banner()

    image_server = None
    monitor_listener = None

    try:

        # ==================================
        # CONFIGURE AZURE VISION
        # ==================================

        server_print("[STARTUP] Configuring Azure AI Vision...")

        vision_url, vision_key = get_vision_config()

        server_print("[READY] Azure AI Vision endpoint configured.")

        # ==================================
        # START IMAGE SERVER
        # ==================================

        image_server = create_server_socket(SERVER_PORT)

        server_print(f"[IMAGE SERVER]   {SERVER_BIND_HOST}:{SERVER_PORT}")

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

        server_print(f"[MONITOR SERVER] {SERVER_BIND_HOST}:{MONITOR_PORT}")

        # ==================================
        # SERVER READY
        # ==================================

        server_print("[READY] Cloud server is running.")
        server_print("[INFO] Waiting for client connections...")
        server_print("")
        server_print("[INFO] Press CTRL+C to stop the server.")
        server_print("-" * 75)

        # ==================================
        # ACCEPT CLIENTS
        # ==================================

        while not stop_event.is_set():

            connection, address = image_server.accept()

            if stop_event.is_set():
                connection.close()
                break

            client_thread = threading.Thread(
                target=handle_client,
                args=(
                    connection,
                    address,
                    vision_url,
                    vision_key
                ),
                daemon=True,
                name="SLS-Image-Client"
            )

            client_thread.start()

    except KeyboardInterrupt:

        server_print("\n[SHUTDOWN] Server stopped by user.")

    except (OSError, ValueError) as error:

        if not stop_event.is_set():
            server_print(f"\n[SERVER ERROR] {error}")

    finally:

        stop_event.set()

        if image_server is not None:
            image_server.close()

        if monitor_listener is not None:
            monitor_listener.close()

        with server_output_lock:
            print("\n" + "=" * 75)
            print("[SHUTDOWN] Server sockets closed.")
            print("[SHUTDOWN] Cloud server stopped.")
            print("=" * 75)


if __name__ == "__main__":
    main()
