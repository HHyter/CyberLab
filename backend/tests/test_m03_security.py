"""Database-independent M03 security and validation checks."""

import sqlite3
import tempfile
import unittest
from pathlib import Path
from typing import cast

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.bootstrap_admin import valid_bootstrap_password_length
from app.core.rate_limit import LoginRateLimiter
from app.core.security import (
    csrf_matches,
    csrf_token,
    hash_password,
    hash_session_token,
    session_token,
    verify_password,
)
from app.database.engine import DatabaseConfigurationError, validate_database_url
from app.models.identity import User
from app.schemas.auth import LoginRequest, UserCreateRequest, UserUpdateRequest
from app.services.legacy import run_vm_action
from app.tools.import_legacy_sqlite import LegacyImportError, import_to_test_database, read_legacy_source


class CredentialTests(unittest.TestCase):
    def test_bootstrap_password_length_allows_local_test_range(self) -> None:
        self.assertFalse(valid_bootstrap_password_length("short"))
        self.assertTrue(valid_bootstrap_password_length("123456"))
        self.assertTrue(valid_bootstrap_password_length("123456789012"))
        self.assertFalse(valid_bootstrap_password_length("x" * 257))

    def test_argon2id_password_hash_and_verification(self) -> None:
        encoded = hash_password("correct-horse-battery-staple")
        self.assertTrue(encoded.startswith("$argon2id$"))
        self.assertTrue(verify_password(encoded, "correct-horse-battery-staple"))
        self.assertFalse(verify_password(encoded, "wrong-password"))

    def test_session_secret_is_not_stored_as_its_digest(self) -> None:
        token = session_token()
        self.assertGreaterEqual(len(token), 32)
        self.assertNotEqual(token, hash_session_token(token))
        self.assertEqual(len(hash_session_token(token)), 64)

    def test_csrf_token_is_bound_to_session_secret(self) -> None:
        token = session_token()
        csrf = csrf_token(token)
        self.assertTrue(csrf_matches(token, csrf))
        self.assertFalse(csrf_matches(session_token(), csrf))


class RateLimitTests(unittest.TestCase):
    def test_attempt_window_expires_and_success_can_clear_key(self) -> None:
        now = [100.0]
        limiter = LoginRateLimiter(attempts=2, window_seconds=10, clock=lambda: now[0])
        self.assertEqual(limiter.allow("127.0.0.1:admin"), (True, 0))
        self.assertEqual(limiter.allow("127.0.0.1:admin"), (True, 0))
        self.assertFalse(limiter.allow("127.0.0.1:admin")[0])
        now[0] += 11
        self.assertEqual(limiter.allow("127.0.0.1:admin"), (True, 0))
        limiter.clear("127.0.0.1:admin")
        self.assertEqual(limiter.allow("127.0.0.1:admin"), (True, 0))


class DatabaseAndSchemaTests(unittest.TestCase):
    def test_database_url_requires_local_postgresql_psycopg(self) -> None:
        valid = validate_database_url("postgresql+psycopg://cyberlab_app:local@127.0.0.1/cyberlab_test")
        self.assertEqual(valid.host, "127.0.0.1")
        for url in (
            "sqlite:///cyberlab.db",
            "postgresql+psycopg://cyberlab_app:local@example.com/cyberlab_test",
            "postgresql+psycopg://cyberlab_app:local@localhost/cyberlab_test",
            "postgresql+psycopg://cyberlab_app:local@127.0.0.1/cyberlab_test?hostaddr=192.0.2.1",
        ):
            with self.subTest(url=url), self.assertRaises(DatabaseConfigurationError):
                validate_database_url(url)

    def test_request_schemas_reject_invalid_or_unexpected_fields(self) -> None:
        with self.assertRaises(ValueError):
            LoginRequest.model_validate({"username": "admin", "password": "x", "is_admin": True})
        with self.assertRaises(ValueError):
            UserCreateRequest(username="admin", display_name="Admin", password="short", role_id=1)
        with self.assertRaises(ValueError):
            UserUpdateRequest(display_name=None)
        with self.assertRaises(ValueError):
            UserUpdateRequest()


class LegacyReaderTests(unittest.TestCase):
    def test_importer_refuses_databases_other_than_cyberlab_test(self) -> None:
        with self.assertRaises(LegacyImportError):
            import_to_test_database(
                Path("unused.sqlite3"),
                "postgresql+psycopg://cyberlab_app:local@127.0.0.1:5432/another_test",
                target_schema="public",
            )

    def test_legacy_reader_accepts_only_timezone_aware_data_and_never_writes(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "legacy-copy.sqlite3"
            with sqlite3.connect(path) as db:
                db.executescript(
                    """
                    CREATE TABLE vms (id TEXT PRIMARY KEY, name TEXT NOT NULL, hypervisor TEXT NOT NULL,
                        os TEXT NOT NULL, role TEXT NOT NULL, state TEXT NOT NULL, cpu INTEGER NOT NULL,
                        memory_gb INTEGER NOT NULL, ip_address TEXT NOT NULL, ref TEXT NOT NULL,
                        network TEXT NOT NULL, updated_at TEXT NOT NULL);
                    CREATE TABLE alerts (id INTEGER PRIMARY KEY, source_key TEXT, source TEXT NOT NULL,
                        agent TEXT NOT NULL, rule_id TEXT NOT NULL, level INTEGER NOT NULL,
                        description TEXT NOT NULL, source_ip TEXT NOT NULL, created_at TEXT NOT NULL,
                        status TEXT NOT NULL);
                    CREATE TABLE audit_logs (id INTEGER PRIMARY KEY, actor TEXT NOT NULL, action TEXT NOT NULL,
                        target TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL);
                    INSERT INTO vms VALUES ('vm-1','fixture','VMware','Windows','test','unknown',2,4,'','','',
                        '2026-01-01T00:00:00+00:00');
                    """
                )
            db.close()
            before = path.read_bytes()
            _fingerprint, records, counts = read_legacy_source(path)
            self.assertEqual(counts, {"vms": 1, "alerts": 0, "audit_logs": 0})
            self.assertEqual(records["vms"][0]["state"], "unknown")
            self.assertEqual(path.read_bytes(), before)

    def test_legacy_vm_action_is_not_simulated_in_m03(self) -> None:
        with self.assertRaises(HTTPException) as raised:
            run_vm_action(cast(Session, None), cast(User, None), "vm-1", "start")
        self.assertEqual(raised.exception.status_code, 501)


if __name__ == "__main__":
    unittest.main()
