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


# ============================================================================
# FUTURE CONFIGURATION: MULTIPLE CAMERAS WITH DIFFERENT SOURCES
# ============================================================================
#
# When needed, replace the current CAMERA REGISTRY with the configuration
# below to assign a different source URL and source type to each camera.
#
# Each camera can independently use:
#   - YouTube
#   - RTSP
#   - Screen
#
# Example:
#
# CAMERAS = [
#     {
#         "camera_id": "camera_01",
#         "source_type": "youtube",
#         "source": "https://www.youtube.com/watch?v=VIDEO_ID_1",
#         "youtube_format": "232",
#         "deno_path": DENO_PATH,
#         "capture_interval": CAPTURE_INTERVAL
#     },
#     {
#         "camera_id": "camera_02",
#         "source_type": "youtube",
#         "source": "https://www.youtube.com/watch?v=VIDEO_ID_2",
#         "youtube_format": "232",
#         "deno_path": DENO_PATH,
#         "capture_interval": CAPTURE_INTERVAL
#     },
#     {
#         "camera_id": "camera_03",
#         "source_type": "rtsp",
#         "source": "rtsp://username:password@192.168.1.101:554/stream1",
#         "youtube_format": None,
#         "deno_path": None,
#         "capture_interval": CAPTURE_INTERVAL
#     },
#     {
#         "camera_id": "camera_04",
#         "source_type": "rtsp",
#         "source": "rtsp://username:password@192.168.1.101:554/stream1",
#         "youtube_format": None,
#         "deno_path": None,
#         "capture_interval": CAPTURE_INTERVAL
#     }
# ]
#
# IMPORTANT:
# 1. Keep camera_id unique for every camera.
# 2. Use the correct source_type for each URL.
# 3. YouTube-specific settings are only needed for YouTube cameras.
# 4. RTSP cameras must have valid RTSP URLs.
# 5. Screen cameras use source=None.
# 6. The current configuration above remains active until you explicitly
#    replace it with the multi-source configuration.
#
# ============================================================================
