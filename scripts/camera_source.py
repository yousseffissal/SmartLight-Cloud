import cv2
import yt_dlp

from scripts.terminal_output import processing_log


CAMERA_IO_TIMEOUT_SECONDS = 15
CAMERA_IO_TIMEOUT_MILLISECONDS = CAMERA_IO_TIMEOUT_SECONDS * 1000


def extract_youtube_stream_url(camera_config, log_progress=True):
    camera_id = camera_config["camera_id"]
    youtube_url = camera_config["source"]

    if not youtube_url:
        raise RuntimeError("YouTube URL is not configured.")

    if log_progress:
        processing_log(
            f"[CAMERA] {camera_id} | Extracting YouTube stream URL."
        )

    options = {
        "format": camera_config["youtube_format"],
        "quiet": True,
        "no_warnings": True,
        "socket_timeout": CAMERA_IO_TIMEOUT_SECONDS,
    }

    deno_path = camera_config["deno_path"]
    if deno_path:
        options["js_runtimes"] = {
            "deno": {
                "path": deno_path,
            },
        }

    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(youtube_url, download=False)

    stream_url = info.get("url")
    if not stream_url:
        raise RuntimeError("Could not extract YouTube stream URL.")

    if log_progress:
        processing_log(
            f"[CAMERA] {camera_id} | YouTube stream URL extracted."
        )

    return stream_url


def open_camera_stream(camera_config, log_progress=True):
    camera_id = camera_config["camera_id"]
    source_type = camera_config["source_type"]
    source = camera_config["source"]

    if source_type == "youtube":
        stream_url = extract_youtube_stream_url(
            camera_config,
            log_progress=log_progress,
        )
    elif source_type == "rtsp":
        if not source:
            raise RuntimeError("RTSP URL is not configured.")
        stream_url = source
    elif source_type == "screen":
        raise ValueError("Screen capture is not supported in load-test mode.")
    else:
        raise ValueError(f"Unsupported source type: {source_type}")

    if log_progress:
        processing_log(
            f"[CAMERA] {camera_id} | Connecting to video source."
        )

    try:
        open_timeout_property = cv2.CAP_PROP_OPEN_TIMEOUT_MSEC
        read_timeout_property = cv2.CAP_PROP_READ_TIMEOUT_MSEC
    except AttributeError as error:
        raise RuntimeError(
            "OpenCV must support camera open and read timeouts."
        ) from error

    cap = cv2.VideoCapture(
        stream_url,
        cv2.CAP_FFMPEG,
        [
            open_timeout_property,
            CAMERA_IO_TIMEOUT_MILLISECONDS,
            read_timeout_property,
            CAMERA_IO_TIMEOUT_MILLISECONDS,
        ],
    )

    if not cap.isOpened():
        cap.release()
        raise RuntimeError("Could not connect to video source.")

    if log_progress:
        processing_log(
            f"[CAMERA] {camera_id} | Video source connected."
        )

    return cap
