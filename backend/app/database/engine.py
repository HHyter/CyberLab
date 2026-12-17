"""PostgreSQL engine configuration and request-scoped sessions."""

import os
from collections.abc import Generator
from functools import lru_cache

from fastapi import HTTPException
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import Session, sessionmaker

from ..core.config import load_dotenv

load_dotenv()


class DatabaseConfigurationError(ValueError):
    """Raised when the application database URL violates local-only policy."""


def validate_database_url(database_url: str) -> URL:
    """Parse a PostgreSQL Psycopg URL and restrict the connection to loopback."""
    try:
        url = make_url(database_url)
    except Exception as exc:
        raise DatabaseConfigurationError("DATABASE_URL is invalid.") from exc

    if url.drivername != "postgresql+psycopg":
        raise DatabaseConfigurationError("DATABASE_URL must use postgresql+psycopg.")
    if url.host not in {"127.0.0.1", "::1"}:
        raise DatabaseConfigurationError("DATABASE_URL must connect to a loopback address.")
    if url.query:
        raise DatabaseConfigurationError("DATABASE_URL query parameters are not permitted.")
    if not url.database or not url.username:
        raise DatabaseConfigurationError("DATABASE_URL must name a database and application role.")
    return url


def create_engine_for_url(database_url: str, *, application_name: str = "cyberlab-manager") -> Engine:
    """Create a bounded synchronous PostgreSQL pool for one local process."""
    url = validate_database_url(database_url)
    engine = create_engine(
        url,
        pool_size=5,
        max_overflow=5,
        pool_timeout=5,
        pool_recycle=1800,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5, "application_name": application_name},
    )

    @event.listens_for(engine, "connect")
    def configure_connection(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("SET TIME ZONE 'UTC'")
            cursor.execute(
                "SELECT rolsuper FROM pg_roles WHERE rolname = current_user"
            )
            is_superuser = cursor.fetchone()[0]
            if is_superuser:
                raise DatabaseConfigurationError(
                    "The application database role must not be a PostgreSQL superuser."
                )
        finally:
            cursor.close()

    return engine


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Build the process engine lazily so the public health route stays DB-free."""
    database_url = os.environ.get("DATABASE_URL", "").strip()
    if not database_url:
        raise DatabaseConfigurationError("DATABASE_URL is required for database operations.")
    return create_engine_for_url(database_url)


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False)


def get_session() -> Generator[Session, None, None]:
    """FastAPI dependency that owns and closes a database session."""
    try:
        session = get_session_factory()()
    except DatabaseConfigurationError as exc:
        raise HTTPException(status_code=503, detail="Database service is unavailable.") from exc
    try:
        yield session
    finally:
        session.close()
