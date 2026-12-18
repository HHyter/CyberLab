"""REST API for persistent VM lifecycle jobs."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ...database.engine import get_session
from ...integrations.hypervisor_contracts import LifecycleAction
from ...models.inventory import VMJob
from ...repositories import inventory as repository
from ...schemas.inventory import VMJobCreate, VMJobPage, VMJobRead
from ...services import jobs as service
from ...services.inventory import InventoryConflictError, InventoryNotFoundError
from ..v1.dependencies import AuthAPIError, AuthContext, request_id, require_csrf, require_permission

router = APIRouter(prefix="/api/v1/jobs", tags=["jobs"])


def _job_read(job: VMJob) -> VMJobRead:
    return VMJobRead(
        id=job.id,
        vm_id=job.vm_id,
        action=job.action,  # type: ignore[arg-type]
        status=job.status,  # type: ignore[arg-type]
        attempt_count=job.attempt_count,
        request_id=job.request_id,
        state_before=job.state_before,
        state_after=job.state_after,
        result=job.result_json,
        error_code=job.error_code,
        created_at=job.created_at,
        started_at=job.started_at,
        finished_at=job.finished_at,
    )


def _map_error(exc: Exception) -> AuthAPIError:
    if isinstance(exc, InventoryNotFoundError):
        return AuthAPIError(404, "not_found", str(exc))
    return AuthAPIError(409, "conflict", str(exc))


@router.get("", response_model=VMJobPage)
def get_jobs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: Literal["queued", "running", "succeeded", "failed", "cancelled", "uncertain"] | None = None,
    _: AuthContext = Depends(require_permission("jobs:read")),
    db: Session = Depends(get_session),
) -> VMJobPage:
    rows, total = repository.list_jobs(db, offset=(page - 1) * page_size, limit=page_size, status=status)
    return VMJobPage(items=[_job_read(row) for row in rows], total=total, page=page, page_size=page_size)


@router.get("/{job_id}", response_model=VMJobRead)
def get_job(
    job_id: UUID,
    _: AuthContext = Depends(require_permission("jobs:read")),
    db: Session = Depends(get_session),
) -> VMJobRead:
    job = repository.job_by_id(db, job_id)
    if job is None:
        raise AuthAPIError(404, "not_found", "Job was not found.")
    return _job_read(job)


@router.post("/vms/{vm_id}", response_model=VMJobRead, status_code=202)
def post_vm_job(
    vm_id: int,
    payload: VMJobCreate,
    request: Request,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    context: AuthContext = Depends(require_permission("vm:operate")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> VMJobRead:
    try:
        job = service.enqueue_job(
            db,
            context.user,
            vm_id,
            LifecycleAction(payload.action),
            request_id(request),
            idempotency_key,
        )
        return _job_read(job)
    except (InventoryNotFoundError, InventoryConflictError) as exc:
        raise _map_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "jobs_unavailable", "The job could not be queued.") from exc


@router.post("/{job_id}/cancel", response_model=VMJobRead)
def post_cancel_job(
    job_id: UUID,
    request: Request,
    context: AuthContext = Depends(require_permission("vm:operate")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> VMJobRead:
    try:
        return _job_read(service.cancel_job(db, context.user, job_id, request_id(request)))
    except (InventoryNotFoundError, InventoryConflictError) as exc:
        raise _map_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "jobs_unavailable", "The job could not be cancelled.") from exc
