import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parents[1]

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
        f"Invalid SOURCE_TYPE: {SOURCE_TYPE}. "
        f"Choose one of: {', '.join(sorted(VALID_SOURCES))}"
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

MAX_FRAMES = int(
    os.getenv("MAX_FRAMES", "60")
)

if CAPTURE_INTERVAL <= 0:
    raise ValueError("CAPTURE_INTERVAL must be positive.")

if MAX_FRAMES <= 0:
    raise ValueError("MAX_FRAMES must be positive.")
