import argparse
import socket
import sys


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

    parser = argparse.ArgumentParser()
    parser.add_argument("--host", required=True)
    parser.add_argument("--port", required=True, type=int)
    arguments = parser.parse_args()

    print("[INFO] Smart Lighting System - Camera Manager", flush=True)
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
