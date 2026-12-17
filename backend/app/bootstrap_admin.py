"""Interactive first-admin bootstrap; no password is accepted as an argument."""

import re
from getpass import getpass

from sqlalchemy.exc import SQLAlchemyError

from .database.engine import get_session_factory
from .services.auth import BootstrapError, create_first_admin

USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{2,63}$")
MIN_BOOTSTRAP_PASSWORD_LENGTH = 6
MAX_BOOTSTRAP_PASSWORD_LENGTH = 256


def valid_bootstrap_password_length(password: str) -> bool:
    """Allow a short local test credential while keeping a generous upper bound."""
    return MIN_BOOTSTRAP_PASSWORD_LENGTH <= len(password) <= MAX_BOOTSTRAP_PASSWORD_LENGTH


def main() -> int:
    username = input("Admin username: ").strip()
    display_name = input("Admin display name: ").strip()
    if not USERNAME_PATTERN.fullmatch(username):
        print("Username must be 3-64 letters, numbers, dots, underscores, or hyphens.")
        return 2
    if not display_name or len(display_name) > 120:
        print("Display name must contain 1-120 characters.")
        return 2

    password = getpass("Admin password (6+ characters): ")
    confirmation = getpass("Confirm admin password: ")
    if not valid_bootstrap_password_length(password):
        print("Password must contain 6-256 characters.")
        return 2
    if password != confirmation:
        print("Passwords did not match.")
        return 2

    try:
        with get_session_factory()() as db:
            user = create_first_admin(db, username, display_name, password)
    except BootstrapError as exc:
        print(str(exc))
        return 1
    except SQLAlchemyError:
        print("Database setup failed. Check DATABASE_URL and Alembic status.")
        return 1
    print(f"Administrator account '{user.username}' created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
