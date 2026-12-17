"""Password, session-token, and CSRF cryptographic helpers."""

import hashlib
import hmac
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from argon2.low_level import Type

PASSWORD_HASHER = PasswordHasher(type=Type.ID)
_DUMMY_HASH = PASSWORD_HASHER.hash(secrets.token_bytes(32).hex())
_CSRF_CONTEXT = b"cyberlab-manager-csrf-v1"


def hash_password(password: str) -> str:
    return PASSWORD_HASHER.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return PASSWORD_HASHER.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def dummy_password_check(password: str) -> None:
    verify_password(_DUMMY_HASH, password)


def session_token() -> str:
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def csrf_token(token: str) -> str:
    """Derive an unpredictable synchronizer token from the HttpOnly session secret."""
    return hmac.new(token.encode("utf-8"), _CSRF_CONTEXT, hashlib.sha256).hexdigest()


def csrf_matches(token: str, supplied: str) -> bool:
    return hmac.compare_digest(csrf_token(token), supplied)
