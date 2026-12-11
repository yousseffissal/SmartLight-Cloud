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
    CAPTURE_INTERVAL,
    CAMERA_COUNT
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
        "camera_id": f"camera_{i:02d}",
        "source_type": SOURCE_TYPE,
        "source": CAMERA_SOURCE,
        "youtube_format": YOUTUBE_FORMAT,
        "deno_path": DENO_PATH,
        "capture_interval": CAPTURE_INTERVAL
    }
    for i in range(1, CAMERA_COUNT + 1)
]


# ==========================================
# REGISTRY SUMMARY
# ==========================================

print(
    f"[CONFIG] {len(CAMERAS)} cameras loaded successfully."
)
