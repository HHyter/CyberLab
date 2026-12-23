#!/usr/bin/env python3
"""Host-only TLS gateway for the small read-only Wazuh Collector API contract."""

from __future__ import annotations

import argparse
import collections
import http.client
import ipaddress
import logging
import re
import ssl
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

MAX_AUTH_HEADER = 12_288
MAX_API_TOKEN = 8_192
MAX_REQUESTS_PER_MINUTE = 300
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
MAX_MANAGER_INFO_BYTES = 256 * 1024
MAX_REQUEST_TARGET_BYTES = 2_048
MAX_AGENT_LIMIT = 500
MAX_AGENT_OFFSET = 9_500
_TOKEN_RE = re.compile(r"^[A-Za-z0-9._~+/-]+=*$")
logger = logging.getLogger("cyberlab.wazuh_gateway")


class GatewayRequestError(ValueError):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status


def normalize_headers(pairs: list[tuple[str, str]]) -> dict[str, str]:
    names = [name.casefold() for name, _ in pairs]
    if len(set(names)) != len(names):
        raise GatewayRequestError(400, "Duplicate headers are not accepted.")
    return {name.casefold(): value for name, value in pairs}


def authorize_request(method: str, target: str, headers: dict[str, str]) -> tuple[str, int]:
    """Return an approved route and response cap, rejecting everything else."""
    if len(target) > MAX_REQUEST_TARGET_BYTES:
        raise GatewayRequestError(414, "Request target exceeds the configured bound.")
    parsed = urlsplit(target)
    if parsed.scheme or parsed.netloc or parsed.fragment or not parsed.path.startswith("/"):
        raise GatewayRequestError(400, "Invalid request target.")

    raw_length = headers.get("content-length", "0")
    transfer_encoding = headers.get("transfer-encoding", "").strip()
    if transfer_encoding:
        raise GatewayRequestError(400, "Transfer encoding is not supported.")
    if not raw_length.isdecimal() or len(raw_length) > 8 or int(raw_length) != 0:
        raise GatewayRequestError(413, "Request bodies are not accepted.")

    authorization = headers.get("authorization", "")
    if len(authorization) > MAX_AUTH_HEADER or "\r" in authorization or "\n" in authorization:
        raise GatewayRequestError(431, "Authorization header exceeds the configured bound.")

    if parsed.path == "/security/user/authenticate":
        if method != "POST":
            raise GatewayRequestError(405, "Method is not allowed.")
        if parsed.query or not authorization.startswith("Basic "):
            raise GatewayRequestError(400, "Authentication request is invalid.")
        if len(authorization) > 2_048:
            raise GatewayRequestError(431, "Authentication header exceeds the configured bound.")
        return "authenticate", MAX_MANAGER_INFO_BYTES

    if parsed.path == "/manager/info":
        if method != "GET":
            raise GatewayRequestError(405, "Method is not allowed.")
        if parsed.query:
            raise GatewayRequestError(400, "Query parameters are not allowed.")
        if not _is_bearer_token(authorization):
            raise GatewayRequestError(401, "Bearer authentication is required.")
        return "manager_info", MAX_MANAGER_INFO_BYTES

    if parsed.path == "/agents":
        if method != "GET":
            raise GatewayRequestError(405, "Method is not allowed.")
        if not _is_bearer_token(authorization):
            raise GatewayRequestError(401, "Bearer authentication is required.")
        try:
            pairs = parse_qsl(parsed.query, keep_blank_values=True, strict_parsing=True)
        except ValueError as exc:
            raise GatewayRequestError(400, "Agent query is invalid.") from exc
        query: dict[str, str] = {}
        for key, value in pairs:
            if key in query:
                raise GatewayRequestError(400, "Duplicate query parameters are not allowed.")
            query[key] = value
        if set(query) != {"limit", "offset", "select"}:
            raise GatewayRequestError(400, "Agent query does not match the approved contract.")
        if not re.fullmatch(r"[0-9]{1,3}", query["limit"]) or not 1 <= int(query["limit"]) <= MAX_AGENT_LIMIT:
            raise GatewayRequestError(400, "Agent page limit exceeds the configured bound.")
        if not re.fullmatch(r"[0-9]{1,4}", query["offset"]) or not 0 <= int(query["offset"]) <= MAX_AGENT_OFFSET:
            raise GatewayRequestError(400, "Agent page offset exceeds the configured bound.")
        if query["select"] != "id,name,status,lastKeepAlive,version":
            raise GatewayRequestError(400, "Agent field selection is not approved.")
        return "agents", MAX_RESPONSE_BYTES

    raise GatewayRequestError(403, "Wazuh API route is not approved for the Collector.")


def _is_bearer_token(value: str) -> bool:
    if not value.startswith("Bearer "):
        return False
    token = value[7:]
    return 0 < len(token) <= MAX_API_TOKEN and bool(_TOKEN_RE.fullmatch(token))


class RequestLimiter:
    def __init__(self, limit: int = MAX_REQUESTS_PER_MINUTE) -> None:
        self.limit = limit
        self._lock = threading.Lock()
        self._requests: dict[str, collections.deque[float]] = {}

    def allow(self, peer: str, now: float | None = None) -> bool:
        current = time.monotonic() if now is None else now
        with self._lock:
            queue = self._requests.setdefault(peer, collections.deque())
            cutoff = current - 60.0
            while queue and queue[0] <= cutoff:
                queue.popleft()
            if len(queue) >= self.limit:
                return False
            queue.append(current)
            return True


class GatewayServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 8

    def __init__(self, address: tuple[str, int], context: ssl.SSLContext, allowed_peer: str) -> None:
        self.allowed_peer = ipaddress.ip_address(allowed_peer)
        self.limiter = RequestLimiter()
        self._slots = threading.BoundedSemaphore(4)
        super().__init__(address, GatewayHandler)
        self.socket = context.wrap_socket(self.socket, server_side=True)


class GatewayHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "CyberLabWazuhGateway"
    sys_version = ""

    def do_GET(self) -> None:
        self._handle()

    def do_POST(self) -> None:
        self._handle()

    def do_PUT(self) -> None:
        self._handle()

    def do_PATCH(self) -> None:
        self._handle()

    def do_DELETE(self) -> None:
        self._handle()

    def _handle(self) -> None:
        self.close_connection = True
        peer = self.client_address[0]
        try:
            peer_ip = ipaddress.ip_address(peer)
        except ValueError:
            self._respond(403, b"Forbidden\n")
            return
        if peer_ip != self.server.allowed_peer:
            self._respond(403, b"Forbidden\n")
            return
        if not self.server._slots.acquire(blocking=False):
            self._respond(503, b"Busy\n", {"Retry-After": "2"})
            return
        try:
            if not self.server.limiter.allow(peer):
                self._respond(429, b"Rate limit exceeded\n", {"Retry-After": "60"})
                return
            try:
                headers = normalize_headers(list(self.headers.items()))
            except GatewayRequestError as exc:
                self._respond(exc.status, f"{exc}\n".encode("ascii", errors="replace"))
                return
            try:
                route, response_limit = authorize_request(self.command, self.path, headers)
            except GatewayRequestError as exc:
                self._respond(exc.status, f"{exc}\n".encode("ascii", errors="replace"))
                return
            upstream_path = self.path
            outbound_headers = {"Accept": "application/json"}
            if "authorization" in headers:
                outbound_headers["Authorization"] = headers["authorization"]
            if "content-type" in headers:
                outbound_headers["Content-Type"] = headers["content-type"]
            if route == "authenticate":
                upstream_method = "POST"
                upstream_path = "/security/user/authenticate"
            elif route == "manager_info":
                upstream_method = "GET"
                upstream_path = "/manager/info"
            else:
                upstream_method = "GET"
            context = ssl.create_default_context(cafile=self.server.ca_certificate)
            context.minimum_version = ssl.TLSVersion.TLSv1_2
            connection = http.client.HTTPSConnection(
                "127.0.0.1", 55001, timeout=5.0, context=context
            )
            try:
                connection.request(upstream_method, upstream_path, headers=outbound_headers)
                response = connection.getresponse()
                body = response.read(response_limit + 1)
                if len(body) > response_limit:
                    self._respond(502, b"Upstream response exceeded the configured bound.\n")
                    return
                response_headers: dict[str, str] = {}
                content_type = response.getheader("Content-Type")
                if content_type:
                    response_headers["Content-Type"] = content_type
                retry_after = response.getheader("Retry-After")
                if retry_after and retry_after.isdecimal():
                    response_headers["Retry-After"] = retry_after[:4]
                self._respond(response.status, body, response_headers)
            finally:
                connection.close()
        except (OSError, ssl.SSLError, http.client.HTTPException) as exc:
            # Log only the exception class; never include headers, tokens, or
            # arbitrary transport text from the upstream exception.
            logger.warning("upstream_unavailable error_type=%s", type(exc).__name__)
            self._respond(502, b"Wazuh API upstream is unavailable.\n")
        finally:
            self.server._slots.release()

    def _respond(self, status: int, body: bytes, headers: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        for name, value in (headers or {}).items():
            if name in {"Content-Type", "Retry-After"}:
                self.send_header(name, value)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Connection", "close")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        path = urlsplit(self.path).path
        route = {
            "/security/user/authenticate": "authenticate",
            "/manager/info": "manager_info",
            "/agents": "agents",
        }.get(path, "rejected")
        logger.info("peer=%s method=%s route=%s", self.client_address[0], self.command, route)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bind-ip", required=True)
    parser.add_argument("--allowed-peer", required=True)
    parser.add_argument("--certificate", required=True)
    parser.add_argument("--private-key", required=True)
    parser.add_argument("--ca-certificate", required=True)
    args = parser.parse_args()
    bind_ip = str(ipaddress.ip_address(args.bind_ip))
    allowed_peer = str(ipaddress.ip_address(args.allowed_peer))
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(args.certificate, args.private_key)
    server = GatewayServer((bind_ip, 55000), context, allowed_peer)
    server.ca_certificate = args.ca_certificate
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    logger.info("Read-only Wazuh gateway listening on the host-only interface.")
    try:
        server.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
