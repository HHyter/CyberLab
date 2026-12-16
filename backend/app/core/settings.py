"""Validated local server settings for the bootstrap application."""

import os
from collections.abc import Mapping
from dataclasses import dataclass


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000


class SettingsError(ValueError):
    """Raised when local server settings would violate the bind boundary."""


@dataclass(frozen=True, slots=True)
class Settings:
    host: str
    port: int


def load_settings(environ: Mapping[str, str] | None = None) -> Settings:
    """Load settings from an environment mapping and reject unsafe values."""
    values = environ if environ is not None else os.environ
    host = values.get("CYBERLAB_HOST", DEFAULT_HOST).strip()
    if host != DEFAULT_HOST:
        raise SettingsError("CYBERLAB_HOST must be 127.0.0.1; remote binding is disabled.")

    raw_port = values.get("CYBERLAB_PORT", str(DEFAULT_PORT)).strip()
    try:
        port = int(raw_port, 10)
    except ValueError as exc:
        raise SettingsError("CYBERLAB_PORT must be an integer from 1 to 65535.") from exc
    if not 1 <= port <= 65535:
        raise SettingsError("CYBERLAB_PORT must be an integer from 1 to 65535.")

    return Settings(host=host, port=port)


def get_settings() -> Settings:
    """Build validated settings from the current process environment."""
    return load_settings()
