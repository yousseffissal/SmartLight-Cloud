
import cv2
import yt_dlp


# ==========================================
# YOUTUBE STREAM EXTRACTION
# ==========================================

def extract_youtube_stream_url(camera_config):

    camera_id = camera_config["camera_id"]
    youtube_url = camera_config["source"]
    youtube_format = camera_config["youtube_format"]
    deno_path = camera_config["deno_path"]

    if not youtube_url:
        raise RuntimeError(
            f"[ERROR] {camera_id}: YouTube URL is not configured."
        )

    print(f"[{camera_id}] Extracting YouTube stream URL...")

    options = {
        "format": youtube_format,
        "quiet": True,
        "no_warnings": True,
    }

    if deno_path:

        options["js_runtimes"] = {
            "deno": {
                "path": deno_path
            }
        }

    with yt_dlp.YoutubeDL(options) as ydl:

        info = ydl.extract_info(
            youtube_url,
            download=False
        )

    stream_url = info.get("url")

    if not stream_url:
        raise RuntimeError(
            f"[ERROR] {camera_id}: Could not extract YouTube stream URL."
        )

    print(f"[{camera_id}] YouTube stream URL extracted successfully.")

    return stream_url


# ==========================================
# OPEN CAMERA STREAM
# ==========================================

def open_camera_stream(camera_config):

    camera_id = camera_config["camera_id"]
    source_type = camera_config["source_type"]
    source = camera_config["source"]

    # --------------------------------------
    # YOUTUBE
    # --------------------------------------

    if source_type == "youtube":

        stream_url = extract_youtube_stream_url(camera_config)

    # --------------------------------------
    # RTSP
    # --------------------------------------

    elif source_type == "rtsp":

        if not source:
            raise RuntimeError(
                f"[ERROR] {camera_id}: RTSP URL is not configured."
            )

        stream_url = source

    # --------------------------------------
    # SCREEN
    # --------------------------------------

    elif source_type == "screen":

        raise ValueError(
            f"[ERROR] {camera_id}: Screen capture "
            "does not use VideoCapture."
        )

    else:

        raise ValueError(
            f"[ERROR] {camera_id}: Unsupported source type: {source_type}"
        )

    # --------------------------------------
    # CONNECT TO VIDEO SOURCE
    # --------------------------------------

    print(f"[{camera_id}] Connecting to video source...")

    cap = cv2.VideoCapture(
        stream_url,
        cv2.CAP_FFMPEG
    )

    if not cap.isOpened():

        cap.release()

        raise RuntimeError(
            f"[ERROR] {camera_id}: Could not connect to video source."
        )

    print(f"[{camera_id}] Video source connected successfully.")

    return cap
