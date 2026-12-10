
import os
from pathlib import Path
from dotenv import load_dotenv


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

PROJECT_DIR = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_DIR / ".env")


# ==========================================
# SERVER NETWORK CONFIGURATION
# ==========================================

# Address used by the Client to connect to Azure VM.
SERVER_HOST = os.getenv(
    "SERVER_HOST",
    "127.0.0.1"
).strip()


# Address used by the Server to listen for connections.
# 0.0.0.0 allows connections through the VM network interfaces.
SERVER_BIND_HOST = os.getenv(
    "SERVER_BIND_HOST",
    "0.0.0.0"
).strip()


# ==========================================
# IMAGE PROCESSING PORT
# ==========================================

SERVER_PORT = int(
    os.getenv("SERVER_PORT", "5001")
)


# ==========================================
# RESOURCE MONITORING PORT
# ==========================================

MONITOR_PORT = int(
    os.getenv("MONITOR_PORT", "5002")
)


# ==========================================
# VALIDATION
# ==========================================

if not SERVER_HOST:
    raise ValueError("[ERROR] SERVER_HOST cannot be empty.")

if not SERVER_BIND_HOST:
    raise ValueError("[ERROR] SERVER_BIND_HOST cannot be empty.")

if not 1 <= SERVER_PORT <= 65535:
    raise ValueError(
        "[ERROR] SERVER_PORT must be between 1 and 65535."
    )

if not 1 <= MONITOR_PORT <= 65535:
    raise ValueError(
        "[ERROR] MONITOR_PORT must be between 1 and 65535."
    )

if SERVER_PORT == MONITOR_PORT:
    raise ValueError(
        "[ERROR] SERVER_PORT and MONITOR_PORT must be different."
    )
