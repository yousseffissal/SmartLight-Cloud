import os
from pathlib import Path
from dotenv import load_dotenv


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

PROJECT_DIR = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_DIR / ".env")


# ==========================================
# SERVER CONNECTION
# ==========================================

SERVER_HOST = os.getenv(
    "SERVER_HOST",
    "127.0.0.1"
).strip()

SERVER_PORT = int(
    os.getenv("SERVER_PORT", "5001")
)


# ==========================================
# VALIDATION
# ==========================================

if not SERVER_HOST:
    raise ValueError("[ERROR] SERVER_HOST cannot be empty.")

if not 1 <= SERVER_PORT <= 65535:
    raise ValueError(
        "[ERROR] SERVER_PORT must be between 1 and 65535."
    )