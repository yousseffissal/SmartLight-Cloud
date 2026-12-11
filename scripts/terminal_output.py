import socket
import subprocess
import sys
import threading
from pathlib import Path


_processing_lock = threading.Lock()
_camera_lock = threading.Lock()
_camera_connection = None
_camera_terminal_failed = False


def processing_log(message):

    with _processing_lock:
        print(message, flush=True)


def camera_log(message):

    global _camera_connection
    global _camera_terminal_failed

    text = str(message).replace("\r", " ").replace("\n", " ")
    connection_error = None

    with _camera_lock:

        if _camera_connection is None:
            fallback = not _camera_terminal_failed
        else:
            fallback = False

            try:
                _camera_connection.sendall(
                    (text + "\n").encode("utf-8")
                )
            except OSError as error:
                _camera_connection = None
                _camera_terminal_failed = True
                connection_error = error

    if connection_error is not None:
        processing_log(
            f"[ERROR] Camera control terminal connection lost: "
            f"{connection_error}"
        )
    elif fallback:
        processing_log(text)


class CameraTerminal:

    def __init__(self):
        self.listener = None
        self.connection = None
        self.process = None

    def start(self):

        global _camera_terminal_failed

        if sys.platform != "win32":
            raise OSError(
                "The separate camera terminal requires Windows."
            )

        with _camera_lock:
            _camera_terminal_failed = False

        listener = socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM
        )
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        listener.settimeout(15)
        self.listener = listener

        host, port = listener.getsockname()
        terminal_script = Path(__file__).with_name(
            "camera_terminal.py"
        )

        command = [
            sys.executable,
            "-u",
            str(terminal_script),
            "--host",
            host,
            "--port",
            str(port)
        ]

        try:
            self.process = subprocess.Popen(
                command,
                cwd=Path(__file__).resolve().parents[1],
                creationflags=subprocess.CREATE_NEW_CONSOLE
            )

            connection, _ = listener.accept()
            connection.settimeout(2)
            self.connection = connection

            global _camera_connection
            with _camera_lock:
                _camera_connection = connection

        except (OSError, socket.timeout) as error:
            self.close()
            raise RuntimeError(
                f"Could not open the camera control terminal: {error}"
            ) from error

    def close(self):

        global _camera_connection
        global _camera_terminal_failed

        with _camera_lock:
            if _camera_connection is self.connection:
                _camera_connection = None
                _camera_terminal_failed = True

        if self.connection is not None:

            try:
                self.connection.shutdown(socket.SHUT_WR)
            except OSError:
                pass

            self.connection.close()
            self.connection = None

        if self.listener is not None:
            self.listener.close()
            self.listener = None

        if self.process is not None:

            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.terminate()
                self.process.wait(timeout=2)

            self.process = None
