# ==========================================
# SMART LIGHTING SYSTEM
# CAMERA REGISTRY
# ==========================================

from config.camera_config import (
    SOURCE_TYPE,
    YOUTUBE_URL,
    YOUTUBE_FORMAT,
    DENO_PATH,
    RTSP_URL,
    CAPTURE_INTERVAL
)


# ==========================================
# COMMON SOURCE CONFIGURATION
# ==========================================

if SOURCE_TYPE == "youtube":
    CAMERA_SOURCE = YOUTUBE_URL

elif SOURCE_TYPE == "rtsp":
    CAMERA_SOURCE = RTSP_URL

elif SOURCE_TYPE == "screen":
    CAMERA_SOURCE = None

else:
    raise ValueError(
        f"[ERROR] Unsupported camera source: {SOURCE_TYPE}"
    )


# ==========================================
# CAMERA REGISTRY
# ==========================================

CAMERAS = [

    {
        "camera_id": "camera_01",
        "source_type": SOURCE_TYPE,
        "source": CAMERA_SOURCE,
        "youtube_format": YOUTUBE_FORMAT,
        "deno_path": DENO_PATH,
        "capture_interval": CAPTURE_INTERVAL
    },

    {
        "camera_id": "camera_02",
        "source_type": SOURCE_TYPE,
        "source": CAMERA_SOURCE,
        "youtube_format": YOUTUBE_FORMAT,
        "deno_path": DENO_PATH,
        "capture_interval": CAPTURE_INTERVAL
    },

    {
        "camera_id": "camera_03",
        "source_type": SOURCE_TYPE,
        "source": CAMERA_SOURCE,
        "youtube_format": YOUTUBE_FORMAT,
        "deno_path": DENO_PATH,
        "capture_interval": CAPTURE_INTERVAL
    }

]
