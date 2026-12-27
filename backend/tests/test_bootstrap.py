"""Bootstrap checks using installed runtime dependencies and unittest."""

import json
import os
import socket
import threading
import time
import unittest
from unittest.mock import patch
from urllib.error import URLError
from urllib.request import urlopen

import uvicorn

from app.core.settings import DEFAULT_HOST, DEFAULT_PORT, Settings, SettingsError, load_settings
from app.main import create_app


class SettingsTests(unittest.TestCase):
    def test_defaults_bind_to_localhost(self) -> None:
        self.assertEqual(load_settings({}), Settings(host=DEFAULT_HOST, port=DEFAULT_PORT))

    def test_rejects_non_loopback_host(self) -> None:
        for host in ("0.0.0.0", "192.0.2.10", "localhost", "::1"):
            with self.subTest(host=host), self.assertRaises(SettingsError):
                load_settings({"CYBERLAB_HOST": host})

    def test_rejects_invalid_port(self) -> None:
        for port in ("", "zero", "0", "65536", "-1"):
            with self.subTest(port=port), self.assertRaises(SettingsError):
                load_settings({"CYBERLAB_PORT": port})

    def test_accepts_valid_port(self) -> None:
        self.assertEqual(load_settings({"CYBERLAB_PORT": "8081"}).port, 8081)

    def test_application_rejects_remote_bind_before_startup(self) -> None:
        with patch.dict(os.environ, {"CYBERLAB_HOST": "0.0.0.0"}):
            with self.assertRaises(SettingsError):
                create_app(database_initializer=lambda: None)


class HealthEndpointTests(unittest.TestCase):
    def test_minimal_health_response_over_loopback_http(self) -> None:
        worker_setting = patch.dict(os.environ, {"CYBERLAB_JOB_WORKER_ENABLED": "false"})
        worker_setting.start()
        self.addCleanup(worker_setting.stop)
        collector_setting = patch.dict(os.environ, {"CYBERLAB_SECURITY_COLLECTOR_ENABLED": "false"})
        collector_setting.start()
        self.addCleanup(collector_setting.stop)
        metrics_setting = patch.dict(os.environ, {"CYBERLAB_RESOURCE_METRICS_ENABLED": "false"})
        metrics_setting.start()
        self.addCleanup(metrics_setting.stop)
        inventory_setting = patch.dict(os.environ, {"CYBERLAB_INVENTORY_SYNC_SECONDS": ""})
        inventory_setting.start()
        self.addCleanup(inventory_setting.stop)
        application = create_app(database_initializer=lambda: None)
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.bind((DEFAULT_HOST, 0))
        listener.listen()
        port = listener.getsockname()[1]
        server = uvicorn.Server(
            uvicorn.Config(
                application,
                host=DEFAULT_HOST,
                port=port,
                lifespan="on",
                log_level="critical",
                access_log=False,
            )
        )
        thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()

        try:
            deadline = time.monotonic() + 5
            for route in ("/api/v1/health", "/api/health"):
                response_body = None
                while time.monotonic() < deadline:
                    try:
                        with urlopen(f"http://{DEFAULT_HOST}:{port}{route}", timeout=0.5) as response:
                            self.assertEqual(response.status, 200)
                            response_body = response.read()
                        break
                    except URLError:
                        if not thread.is_alive():
                            self.fail("Uvicorn exited before the health endpoint became available.")
                        time.sleep(0.05)
                self.assertIsNotNone(response_body, f"{route} did not respond within five seconds.")
                assert response_body is not None
                self.assertEqual(json.loads(response_body), {"status": "ok"})
        finally:
            server.should_exit = True
            thread.join(timeout=5)
            if thread.is_alive():
                server.force_exit = True
                thread.join(timeout=1)
            listener.close()
        self.assertFalse(thread.is_alive(), "Test Uvicorn server did not stop cleanly.")


if __name__ == "__main__":
    unittest.main()
