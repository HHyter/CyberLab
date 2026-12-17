"""Legacy file helpers; PostgreSQL persistence lives in repositories."""

import json
from datetime import UTC, datetime
from pathlib import Path

from .config import CONFIG_DIR


def utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def read_json(path: Path, fallback):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return fallback
