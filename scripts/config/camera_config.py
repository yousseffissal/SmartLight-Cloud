import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_DIR / ".env")

# ==========================================
# SOURCE CONFIGURATION
# ==========================================

SOURCE_TYPE = os.getenv(
    "SOURCE_TYPE",
    "youtube"
).strip().lower()

VALID_SOURCES = {"youtube", "rtsp", "screen"}

if SOURCE_TYPE not in VALID_SOURCES:
    raise ValueError(
        f"[ERROR] Invalid SOURCE_TYPE: {SOURCE_TYPE}. "
        f"[ERROR] Choose one of: {', '.join(sorted(VALID_SOURCES))}"
    )

# ==========================================
# YOUTUBE
# ==========================================

YOUTUBE_URL = os.getenv("YOUTUBE_URL", "").strip()

YOUTUBE_FORMAT = os.getenv(
    "YOUTUBE_FORMAT",
    "232"
).strip()

DENO_PATH = os.getenv("DENO_PATH", "").strip() or None

# ==========================================
# IP CAMERA
# ==========================================

RTSP_URL = os.getenv("SLS_RTSP_URL", "").strip()

# ==========================================
# CAPTURE
# ==========================================

CAPTURE_INTERVAL = int(
    os.getenv("CAPTURE_INTERVAL", "10")
)

if CAPTURE_INTERVAL <= 0:
    raise ValueError("[ERROR] CAPTURE_INTERVAL must be positive.")

# ==========================================
# CAMERA COUNT
# ==========================================

try:
    CAMERA_COUNT = int(
        os.getenv("CAMERA_COUNT", "9")
    )
except ValueError:
    raise ValueError(
        "[ERROR] CAMERA_COUNT must be a valid integer."
    )

if CAMERA_COUNT < 1:
    raise ValueError(
        "[ERROR] CAMERA_COUNT must be at least 1."
    )
