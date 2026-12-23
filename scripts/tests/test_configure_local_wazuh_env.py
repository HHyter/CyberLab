import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "configure-local-wazuh-env.py"
SPEC = importlib.util.spec_from_file_location("configure_local_wazuh_env", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class LocalWazuhEnvironmentTests(unittest.TestCase):
    def payload(self) -> dict[str, str]:
        return {key: "safe-value" for key in MODULE.ALLOWED_KEYS} | {
            "WAZUH_API_PASSWORD": "test-only-secret-value",
            "CYBERLAB_SECURITY_COLLECTOR_ENABLED": "false",
        }

    def test_updates_only_allowed_keys_without_printing_secret(self):
        with tempfile.TemporaryDirectory() as directory:
            env_file = Path(directory) / ".env"
            env_file.write_text("DATABASE_URL=preserve-this\nWAZUH_API_USER=old-user\n", encoding="utf-8")
            payload = self.payload()
            output = io.StringIO()
            with patch.object(MODULE, "ENV_FILE", env_file), patch.object(
                MODULE, "sys", stdin=io.StringIO(json.dumps(payload) + "\n")
            ), redirect_stdout(output):
                result = MODULE.main()
            content = env_file.read_text(encoding="utf-8")
            self.assertEqual(result, 0)
            self.assertIn("DATABASE_URL=preserve-this", content)
            self.assertIn("CYBERLAB_SECURITY_COLLECTOR_ENABLED=false", content)
            self.assertIn("WAZUH_API_PASSWORD=test-only-secret-value", content)
            self.assertNotIn("test-only-secret-value", output.getvalue())

    def test_rejects_extra_key_and_newline_injection_without_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            env_file = Path(directory) / ".env"
            original = "DATABASE_URL=preserve-this\n"
            env_file.write_text(original, encoding="utf-8")
            extra = self.payload() | {"DATABASE_URL": "replace"}
            with patch.object(MODULE, "ENV_FILE", env_file), patch.object(
                MODULE, "sys", stdin=io.StringIO(json.dumps(extra) + "\n")
            ), redirect_stdout(io.StringIO()):
                self.assertEqual(MODULE.main(), 2)
            self.assertEqual(env_file.read_text(encoding="utf-8"), original)

            injected = self.payload() | {"WAZUH_API_USER": "user\nDATABASE_URL=attacker"}
            with patch.object(MODULE, "ENV_FILE", env_file), patch.object(
                MODULE, "sys", stdin=io.StringIO(json.dumps(injected) + "\n")
            ), redirect_stdout(io.StringIO()):
                self.assertEqual(MODULE.main(), 2)
            self.assertEqual(env_file.read_text(encoding="utf-8"), original)


if __name__ == "__main__":
    unittest.main()
