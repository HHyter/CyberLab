#!/usr/bin/env python3
"""Create a dedicated read-only Wazuh API identity for CyberLab's Collector.

Run as root on the Wazuh Manager. The two stdin lines are the current built-in
admin password and the Collector password. Neither value is
accepted on the command line or written to this script's output.
"""

from __future__ import annotations

import json
import ssl
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API_ROOT = "https://127.0.0.1:55001"
CA_FILE = "/etc/cyberlab/wazuh-api-ca/ca.crt"
USERNAME = "cyberlab-collector-runtime"
REQUIRED_ROLES = ("agents_readonly", "cluster_readonly")
MAX_BODY_BYTES = 2 * 1024 * 1024


class ProvisionError(RuntimeError):
    """Safe, non-secret provisioning failure."""


class APIHTTPError(ProvisionError):
    def __init__(self, status: int) -> None:
        self.status = status
        super().__init__(f"Wazuh API request failed with HTTP {status}.")


def api_request(
    context: ssl.SSLContext,
    method: str,
    path: str,
    *,
    basic_user: str | None = None,
    basic_password: str | None = None,
    token: str | None = None,
    body: dict[str, object] | None = None,
) -> dict[str, object]:
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    elif basic_user is not None and basic_password is not None:
        import base64

        pair = f"{basic_user}:{basic_password}".encode()
        headers["Authorization"] = f"Basic {base64.b64encode(pair).decode('ascii')}"
    data = None
    if body is not None:
        data = json.dumps(body, separators=(",", ":")).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = Request(f"{API_ROOT}{path}", data=data, headers=headers, method=method)
    try:
        with urlopen(request, context=context, timeout=6) as response:
            raw = response.read(MAX_BODY_BYTES + 1)
    except HTTPError as exc:
        # Do not echo server-controlled text: an API error may include values
        # copied from an authentication or provisioning request.
        raise APIHTTPError(exc.code) from None
    except (OSError, URLError, ssl.SSLError) as exc:
        raise ProvisionError("Wazuh API transport or certificate verification failed.") from exc
    if len(raw) > MAX_BODY_BYTES:
        raise ProvisionError("Wazuh API response exceeded the configured bound.")
    try:
        value = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ProvisionError("Wazuh API returned invalid JSON.") from exc
    if not isinstance(value, dict):
        raise ProvisionError("Wazuh API returned an invalid response envelope.")
    if value.get("error") not in (0, None):
        error_code = value.get("error")
        safe_error_code = error_code if type(error_code) is int else "unknown"
        raise ProvisionError(f"Wazuh API reported request error code {safe_error_code}.")
    return value


def token_from(context: ssl.SSLContext, username: str, password: str) -> str:
    result = api_request(
        context,
        "POST",
        "/security/user/authenticate",
        basic_user=username,
        basic_password=password,
    )
    data = result.get("data")
    token = data.get("token") if isinstance(data, dict) else None
    if not isinstance(token, str) or not token or len(token) > 8192:
        raise ProvisionError("Wazuh API authentication did not return a valid token.")
    return token


def items_from(result: dict[str, object]) -> list[dict[str, object]]:
    data = result.get("data")
    items = data.get("affected_items") if isinstance(data, dict) else None
    if not isinstance(items, list) or any(not isinstance(item, dict) for item in items):
        raise ProvisionError("Wazuh API returned an invalid item collection.")
    return items


def created_id(result: dict[str, object]) -> str:
    items = items_from(result)
    if len(items) != 1 or items[0].get("id") is None:
        raise ProvisionError("Wazuh API did not confirm exactly one created item.")
    return str(items[0]["id"])


def role_ids(context: ssl.SSLContext, token: str) -> dict[str, str]:
    roles = items_from(api_request(context, "GET", "/security/roles", token=token))
    result: dict[str, str] = {}
    for required in REQUIRED_ROLES:
        matches = [str(item["id"]) for item in roles if item.get("name") == required and item.get("id") is not None]
        if len(matches) != 1:
            raise ProvisionError("A required Wazuh read-only role was not uniquely verified.")
        result[required] = matches[0]
    return result


def ensure_user(
    context: ssl.SSLContext,
    token: str,
    password: str,
) -> str:
    users = items_from(api_request(context, "GET", "/security/users", token=token))
    matches = [item for item in users if item.get("username") == USERNAME]
    if len(matches) > 1:
        raise ProvisionError("The Collector API user is duplicated; refusing to modify it.")
    if matches:
        user_id = matches[0].get("id")
        if user_id is None:
            raise ProvisionError("The existing Collector API user has no verified ID.")
        # Never rotate an existing credential during a verification rerun.
        # Wazuh 4.14 can authenticate immediately after a password update but
        # reject the resulting bearer token. Reuse must prove the supplied
        # credential via token_from() below, without mutating the account.
        return str(user_id)
    return created_id(
        api_request(
            context,
            "POST",
            "/security/users",
            token=token,
            body={"username": USERNAME, "password": password},
        )
    )


def user_role_ids(context: ssl.SSLContext, token: str, user_id: str) -> set[str]:
    users = items_from(api_request(context, "GET", "/security/users", token=token))
    matches = [item for item in users if str(item.get("id")) == user_id]
    if len(matches) != 1:
        raise ProvisionError("The Collector API user was not uniquely found after configuration.")
    roles = matches[0].get("roles")
    if not isinstance(roles, list):
        raise ProvisionError("The Collector API user role list is invalid.")
    return {str(item) for item in roles}


def validate_collector_role_set(actual: set[str], required: set[str]) -> None:
    if actual != required:
        raise ProvisionError("The Collector API user must have exactly the approved read-only roles.")


def main() -> int:
    values = [line.rstrip("\r\n") for line in sys.stdin]
    if len(values) != 2 or not all(values):
        print("WAZUH_API_COLLECTOR_BLOCKED reason=missing_secure_stdin_credentials")
        return 2
    admin_password, collector_password = values
    context = ssl.create_default_context(cafile=CA_FILE)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    stage = "administrator_authentication"
    try:
        admin_token = token_from(context, "wazuh", admin_password)
        stage = "readonly_role_check"
        required_role_ids = role_ids(context, admin_token)
        stage = "collector_user_configuration"
        user_id = ensure_user(context, admin_token, collector_password)
        stage = "collector_role_assignment"
        assigned_role_ids = user_role_ids(context, admin_token, user_id)
        for role_id in required_role_ids.values():
            if role_id in assigned_role_ids:
                continue
            linked = api_request(
                context,
                "POST",
                f"/security/users/{user_id}/roles?role_ids={role_id}",
                token=admin_token,
            )
            linked_items = items_from(linked)
            if len(linked_items) != 1 or str(user_id) != str(linked_items[0].get("id")):
                raise ProvisionError("Wazuh did not confirm the Collector role assignment.")
            granted = linked_items[0].get("roles")
            if not isinstance(granted, list) or role_id not in {str(item) for item in granted}:
                raise ProvisionError("The Collector read-only role assignment was not effective.")
            assigned_role_ids.add(role_id)
        persisted_role_ids = user_role_ids(context, admin_token, user_id)
        validate_collector_role_set(persisted_role_ids, set(required_role_ids.values()))
        # Wazuh 4.14 invalidates tokens when a user's password/roles change.
        # Let the manager's RBAC state settle before issuing the new token.
        time.sleep(2)
        stage = "collector_authentication"
        collector_token = token_from(context, USERNAME, collector_password)
        stage = "collector_identity_check"
        identity = api_request(context, "GET", "/security/users/me", token=collector_token)
        if not isinstance(identity.get("data"), dict):
            raise ProvisionError("The Collector API token did not return a valid identity.")
        stage = "collector_manager_info_read"
        info = api_request(context, "GET", "/manager/info", token=collector_token)
        info_items = items_from(info)
        if len(info_items) != 1 or info_items[0].get("version") != "v4.14.11":
            raise ProvisionError("The Collector API identity could not verify Wazuh Manager 4.14.11.")
        stage = "collector_agent_list_read"
        agents = api_request(
            context,
            "GET",
            "/agents?limit=1&offset=0&select=id,name,status,lastKeepAlive,version",
            token=collector_token,
        )
        agent_data = agents.get("data")
        count = agent_data.get("total_affected_items") if isinstance(agent_data, dict) else None
        if type(count) is not int or not 0 <= count <= 500:
            raise ProvisionError("The Collector API identity returned an invalid agent count.")
    except ProvisionError as exc:
        print(f"WAZUH_API_COLLECTOR_BLOCKED stage={stage} reason={exc}")
        return 1
    finally:
        admin_password = ""
        collector_password = ""
    print(f"WAZUH_API_COLLECTOR_PASS user={USERNAME} roles=agents_readonly,cluster_readonly version=4.14.11 agent_count={count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
