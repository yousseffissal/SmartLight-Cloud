import argparse
import ctypes
import socket
import sys


def set_console_title():

    if sys.platform != "win32":
        return

    try:
        set_title = ctypes.windll.kernel32.SetConsoleTitleW
        set_title.argtypes = [ctypes.c_wchar_p]
        set_title.restype = ctypes.c_bool

        if not set_title("Smart Lighting System - Cameras Management"):
            print(
                "[WARNING] Could not set the camera terminal title.",
                flush=True
            )
    except (AttributeError, OSError) as error:
        print(
            f"[WARNING] Could not set the camera terminal title: {error}",
            flush=True
        )


def attach_console_output():

    try:
        sys.stdout = open(
            "CONOUT$",
            "w",
            encoding="utf-8",
            buffering=1
        )
        sys.stderr = open(
            "CONOUT$",
            "w",
            encoding="utf-8",
            buffering=1
        )
    except OSError as error:
        print(
            f"[WARNING] Could not attach to the new console output: {error}",
            file=sys.stderr,
            flush=True
        )


def main():

    attach_console_output()
    set_console_title()

    parser = argparse.ArgumentParser()
    parser.add_argument("--host", required=True)
    parser.add_argument("--port", required=True, type=int)
    arguments = parser.parse_args()

    print("=" * 75, flush=True)
    print("                    SMART LIGHTING SYSTEM", flush=True)
    print("                         CAMERAS MANAGER", flush=True)
    print("=" * 75, flush=True)
    print(
        "[INFO] Camera control is available through the graphical Dashboard.",
        flush=True
    )
    print(
        "[INFO] Use the Dashboard to start or stop individual cameras or all cameras.",
        flush=True
    )
    print("-" * 75, flush=True)

    try:
        connection = socket.create_connection(
            (arguments.host, arguments.port),
            timeout=10
        )
    except OSError as error:
        print(
            f"[ERROR] Could not connect to the camera log relay: {error}",
            flush=True
        )
        return

    with connection:
        with connection.makefile("rb") as stream:
            for line in stream:
                message = line.decode(
                    "utf-8",
                    errors="replace"
                ).rstrip("\r\n")
                print(message, flush=True)


if __name__ == "__main__":
    main()
