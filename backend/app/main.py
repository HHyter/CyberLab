"""FastAPI application entry point."""

from collections.abc import Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.router import api_router
from .core.config import ALLOWED_ORIGINS
from .core.database import initialize_db
from .core.settings import get_settings


def create_app(database_initializer: Callable[[], None] = initialize_db) -> FastAPI:
    """Build the application; tests can inject a no-op initializer."""
    get_settings()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        database_initializer()
        yield

    application = FastAPI(
        title="CyberLab Manager API",
        description="Quản lý lab đa hypervisor, giám sát tài nguyên và tiếp nhận cảnh báo bảo mật.",
        version="0.1.0",
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT"],
        allow_headers=["Authorization", "Content-Type"],
    )
    application.include_router(api_router)
    return application


app = create_app()
