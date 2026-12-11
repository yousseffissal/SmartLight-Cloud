import threading


_processing_lock = threading.Lock()


def processing_log(message):
    text = str(message).replace("\r", " ").replace("\n", " ")

    with _processing_lock:
        print(text, flush=True)
