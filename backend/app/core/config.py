"""Paths and environment configuration."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BACKEND = ROOT / "backend"
CONFIG_DIR = ROOT / "config"
DATA_DIR = BACKEND / "data"
DB_PATH = DATA_DIR / "cyberlab.sqlite3"


def load_dotenv() -> None:
    """Load simple KEY=VALUE entries without overriding process environment."""
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip("\"'")
        if key and key.replace("_", "").isalnum():
            os.environ.setdefault(key, value)


load_dotenv()
MODE = os.getenv("CYBERLAB_MODE", "demo").strip().lower()
INGEST_TOKEN = os.getenv("CYBERLAB_INGEST_TOKEN", "")
ALLOWED_ORIGINS = [
    item.strip()
    for item in os.getenv(
        "CYBERLAB_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if item.strip()
]
