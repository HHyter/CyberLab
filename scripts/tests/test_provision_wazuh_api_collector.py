import importlib.util
import io
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

SCRIPT = Path(__file__).resolve().parents[1] / "provision-wazuh-api-collector.py"
SPEC = importlib.util.spec_from_file_location("provision_wazuh_api_collector", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class CollectorProvisionTests(unittest.TestCase):
    def test_existing_identity_is_not_password_rotated(self):
        envelope = {"data": {"affected_items": [{"id": 42, "username": MODULE.USERNAME}]}}
        with patch.object(MODULE, "api_request", return_value=envelope) as request:
            self.assertEqual(MODULE.ensure_user(None, "admin-token", "unused-secret"), "42")
        self.assertEqual(request.call_count, 1)
        self.assertEqual(request.call_args.args[1], "GET")

    def test_duplicate_identity_is_rejected_without_mutation(self):
        envelope = {
            "data": {
                "affected_items": [
                    {"id": 42, "username": MODULE.USERNAME},
                    {"id": 43, "username": MODULE.USERNAME},
                ]
            }
        }
        with patch.object(MODULE, "api_request", return_value=envelope) as request, self.assertRaises(
            MODULE.ProvisionError
        ):
            MODULE.ensure_user(None, "admin-token", "unused-secret")
        self.assertEqual(request.call_count, 1)
        self.assertEqual(request.call_args.args[1], "GET")

    def test_collector_role_set_must_be_exact(self):
        with patch.object(MODULE, "api_request") as request, self.assertRaises(MODULE.ProvisionError):
            MODULE.validate_collector_role_set({"4", "6", "99"}, {"4", "6"})
        request.assert_not_called()

    def test_http_error_body_is_not_exposed(self):
        secret_text = "private-response-value-do-not-print"
        error = HTTPError(
            "https://127.0.0.1:55001/security/users",
            400,
            "Bad request",
            {},
            io.BytesIO(json.dumps({"detail": secret_text}).encode()),
        )
        with patch.object(MODULE, "urlopen", side_effect=error), self.assertRaises(MODULE.APIHTTPError) as caught:
            MODULE.api_request(None, "GET", "/security/users")
        self.assertIn("HTTP 400", str(caught.exception))
        self.assertNotIn(secret_text, str(caught.exception))

    def test_api_error_message_and_details_are_not_exposed(self):
        secret_text = "private-response-value-do-not-print"
        payload = {
            "error": 1205,
            "message": secret_text,
            "data": {"failed_items": [{"error": 1, "message": secret_text}]},
        }
        with patch.object(MODULE, "urlopen", return_value=io.BytesIO(json.dumps(payload).encode())), self.assertRaises(
            MODULE.ProvisionError
        ) as caught:
            MODULE.api_request(None, "GET", "/security/users")
        self.assertIn("1205", str(caught.exception))
        self.assertNotIn(secret_text, str(caught.exception))


if __name__ == "__main__":
    unittest.main()
