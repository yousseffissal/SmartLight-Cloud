import cv2
import yt_dlp

from camera_config import (
    SOURCE_TYPE,
    YOUTUBE_URL,
    YOUTUBE_FORMAT,
    DENO_PATH,
    RTSP_URL
)


def extract_youtube_stream_url():

    if not YOUTUBE_URL:
        raise RuntimeError("YOUTUBE_URL is not configured.")

    print("Extracting YouTube stream URL...")

    options = {
        "format": YOUTUBE_FORMAT,
        "quiet": True,
        "no_warnings": True,
    }

    if DENO_PATH:
        options["js_runtimes"] = {
            "deno": {
                "path": DENO_PATH
            }
        }

    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(
            YOUTUBE_URL,
            download=False
        )

    stream_url = info.get("url")

    if not stream_url:
        raise RuntimeError(
            "Could not extract YouTube stream URL."
        )

    print("YouTube stream URL extracted successfully!")

    return stream_url


def open_camera_stream():

    if SOURCE_TYPE == "youtube":

        stream_url = extract_youtube_stream_url()

    elif SOURCE_TYPE == "rtsp":

        print("Selected source: IP Camera (RTSP)")

        if not RTSP_URL:
            raise RuntimeError(
                "SLS_RTSP_URL is not configured."
            )

        stream_url = RTSP_URL

    else:

        raise ValueError(
            f"{SOURCE_TYPE} is not a network camera source."
        )

    print("Connecting to video stream...")

    cap = cv2.VideoCapture(
        stream_url,
        cv2.CAP_FFMPEG
    )

    if not cap.isOpened():

        cap.release()

        raise RuntimeError(
            f"Could not connect to {SOURCE_TYPE}."
        )

    print("Video stream connected successfully!")

    return cap
