#!/usr/bin/env python3
"""Set local-only Wazuh Collector variables without echoing secrets."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / "backend" / ".env"
ALLOWED_KEYS = {
    "WAZUH_MANAGER_KEY",
    "WAZUH_VERSION_LINE",
    "WAZUH_API_URL",
    "WAZUH_API_USER",
    "WAZUH_API_PASSWORD",
    "WAZUH_API_CA_BUNDLE",
    "WAZUH_SSH_HOST",
    "WAZUH_SSH_PORT",
    "WAZUH_SSH_USER",
    "WAZUH_SSH_KEY_FILE",
    "WAZUH_SSH_KNOWN_HOSTS",
    "WAZUH_ALERTS_FILE",
    "WAZUH_POLL_SECONDS",
    "CYBERLAB_SECURITY_COLLECTOR_ENABLED",
}


def main() -> int:
    try:
        supplied = json.loads(sys.stdin.readline())
    except (json.JSONDecodeError, UnicodeDecodeError):
        print("LOCAL_WAZUH_ENV_BLOCKED reason=invalid_stdin_payload")
        return 2
    if (
        not isinstance(supplied, dict)
        or set(supplied) != ALLOWED_KEYS
        or any(not isinstance(value, str) or any(char in value for char in "\r\n\0") for value in supplied.values())
    ):
        print("LOCAL_WAZUH_ENV_BLOCKED reason=unexpected_configuration_keys")
        return 2
    if not ENV_FILE.is_file():
        print("LOCAL_WAZUH_ENV_BLOCKED reason=backend_env_missing")
        return 2
    original = ENV_FILE.read_text(encoding="utf-8").splitlines()
    result: list[str] = []
    written: set[str] = set()
    for line in original:
        key = line.split("=", 1)[0].strip() if "=" in line else ""
        if key in supplied:
            if key not in written:
                result.append(f"{key}={supplied[key]}")
                written.add(key)
        else:
            result.append(line)
    result.extend(f"{key}={value}" for key, value in supplied.items() if key not in written)
    ENV_FILE.write_text("\n".join(result) + "\n", encoding="utf-8")
    print(f"LOCAL_WAZUH_ENV_UPDATED keys={len(supplied)} secrets=not_printed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
