"""FastAPI application entry point."""

import asyncio
import os
from collections.abc import Callable
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from .api.router import api_router
from .api.v1.dependencies import AuthAPIError
from .core.config import ALLOWED_ORIGINS
from .core.settings import get_settings
from .realtime.websocket import router as realtime_router


def create_app(database_initializer: Callable[[], None] | None = None) -> FastAPI:
    """Build the application without mutating databases or running migrations at startup."""
    get_settings()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        if database_initializer is not None:
            database_initializer()
        stop = asyncio.Event()
        background: list[asyncio.Task[None]] = []
        worker_enabled = os.environ.get("CYBERLAB_JOB_WORKER_ENABLED", "false").strip().casefold()
        if worker_enabled not in {"true", "false"}:
            raise RuntimeError("CYBERLAB_JOB_WORKER_ENABLED must be true or false.")
        interval_value = os.environ.get("CYBERLAB_INVENTORY_SYNC_SECONDS", "").strip()
        security_worker_enabled = os.environ.get("CYBERLAB_SECURITY_COLLECTOR_ENABLED", "false").strip().casefold()
        metrics_worker_enabled = os.environ.get("CYBERLAB_RESOURCE_METRICS_ENABLED", "false").strip().casefold()
        if security_worker_enabled not in {"true", "false"}:
            raise RuntimeError("CYBERLAB_SECURITY_COLLECTOR_ENABLED must be true or false.")
        if metrics_worker_enabled not in {"true", "false"}:
            raise RuntimeError("CYBERLAB_RESOURCE_METRICS_ENABLED must be true or false.")
        if worker_enabled == "true" or interval_value or security_worker_enabled == "true" or metrics_worker_enabled == "true":
            from .database.engine import get_session_factory

            session_factory = get_session_factory()
            if worker_enabled == "true" or interval_value:
                from .api.v1.hypervisors import get_hypervisor_service

                hypervisors = get_hypervisor_service()
            if worker_enabled == "true":
                from .services.jobs import VMJobWorker

                worker = VMJobWorker(session_factory, hypervisors)
                background.append(asyncio.create_task(worker.serve(stop), name="cyberlab-vm-job-worker"))
            if interval_value:
                from .workers.inventory_reconciler import InventoryReconciler

                try:
                    interval_seconds = int(interval_value)
                except ValueError as exc:
                    raise RuntimeError("CYBERLAB_INVENTORY_SYNC_SECONDS must be an integer.") from exc
                reconciler = InventoryReconciler(session_factory, hypervisors, interval_seconds=interval_seconds)
                background.append(asyncio.create_task(reconciler.serve(stop), name="cyberlab-inventory-reconciler"))
            if security_worker_enabled == "true":
                from .integrations.wazuh import WazuhConfigurationError, WazuhSettings
                from .workers.security_collector import SecurityCollectorWorker

                settings = WazuhSettings.from_env()
                if settings.status != "configured_unverified":
                    raise WazuhConfigurationError(
                        "Wazuh collector is enabled but the read-only API and SFTP trust settings are incomplete."
                    )
                collector = SecurityCollectorWorker(session_factory)
                background.append(asyncio.create_task(collector.serve(stop), name="cyberlab-security-collector"))
            if metrics_worker_enabled == "true":
                from .workers.resource_metrics import ResourceMetricsWorker

                metrics_interval_value = os.environ.get("CYBERLAB_RESOURCE_METRICS_SECONDS", "300").strip()
                try:
                    metrics_interval_seconds = int(metrics_interval_value)
                except ValueError as exc:
                    raise RuntimeError("CYBERLAB_RESOURCE_METRICS_SECONDS must be an integer.") from exc
                metrics_worker = ResourceMetricsWorker(session_factory, interval_seconds=metrics_interval_seconds)
                background.append(asyncio.create_task(metrics_worker.serve(stop), name="cyberlab-resource-metrics"))
        try:
            yield
        finally:
            stop.set()
            if background:
                await asyncio.gather(*background, return_exceptions=True)

    application = FastAPI(
        title="CyberLab Manager API",
        description="Quản lý lab đa hypervisor, giám sát tài nguyên và tiếp nhận cảnh báo bảo mật.",
        version="0.1.0",
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
    )

    @application.middleware("http")
    async def add_request_id(request, call_next):
        request.state.request_id = str(uuid4())
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        return response

    @application.exception_handler(AuthAPIError)
    async def auth_error_handler(request, exc: AuthAPIError):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "code": exc.code,
                "message": exc.message,
                "request_id": request.state.request_id,
            },
            headers=exc.headers,
        )

    @application.exception_handler(SQLAlchemyError)
    async def database_error_handler(request, _exc: SQLAlchemyError):
        return JSONResponse(
            status_code=503,
            content={
                "code": "database_unavailable",
                "message": "Database service is unavailable.",
                "request_id": request.state.request_id,
            },
        )

    @application.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={
                "code": "validation_error",
                "message": "Request data is invalid.",
                "request_id": request.state.request_id,
                "details": [
                    {"field": ".".join(str(part) for part in error["loc"]), "code": error["type"]}
                    for error in exc.errors()
                ],
            },
        )

    @application.exception_handler(HTTPException)
    async def http_error_handler(request: Request, exc: HTTPException):
        codes = {401: "unauthorized", 403: "forbidden", 404: "not_found", 409: "conflict", 429: "rate_limited", 503: "service_unavailable"}
        public_message = {
            401: "Authentication is required.",
            403: "The request is not permitted.",
            404: "The requested resource was not found.",
            429: "Too many requests. Try again later.",
            503: "A required service is unavailable.",
        }.get(exc.status_code, "The request could not be completed.")
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "code": codes.get(exc.status_code, "request_failed"),
                "message": public_message,
                "request_id": request.state.request_id,
            },
            headers=exc.headers,
        )

    application.include_router(api_router)
    application.include_router(realtime_router)
    return application


app = create_app()
