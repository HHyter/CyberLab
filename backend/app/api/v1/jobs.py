"""REST API for persistent VM lifecycle jobs."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ...database.engine import get_session
from ...integrations.hypervisor_contracts import LifecycleAction
from ...models.inventory import VMJob
from ...repositories import inventory as repository
from ...schemas.inventory import VMJobCreate, VMJobPage, VMJobRead, VMJobResolveUnconfirmed
from ...services import jobs as service
from ...services.inventory import InventoryConflictError, InventoryNotFoundError
from ..v1.dependencies import AuthAPIError, AuthContext, request_id, require_csrf, require_permission

router = APIRouter(prefix="/api/v1/jobs", tags=["jobs"])


def _job_read(job: VMJob) -> VMJobRead:
    vm = job.vm
    if job.status == "uncertain":
        phase = (job.result_json or {}).get("phase")
        if phase == "provider_command_timeout":
            human_result = "The provider command timed out after dispatch began. The job remains uncertain; refresh observations and verify in the hypervisor. No automatic retry was made."
        elif phase == "state_verification":
            human_result = "The provider accepted the command, but the final state could not be verified. The job remains uncertain; refresh observations before deciding what to do next."
        elif phase == "dispatch_attempted_unknown":
            human_result = "Provider dispatch began, but its outcome could not be determined. The job remains uncertain; refresh observations and verify in the hypervisor."
        elif phase == "pre_dispatch_unknown":
            human_result = "The worker failed before provider dispatch. The job remains uncertain because the result could not be saved reliably; verify the current observation before acting."
        else:
            human_result = "Outcome is uncertain and the timeout phase was not recorded. No automatic retry was made; refresh observations and verify in the hypervisor before deciding what to do next."
    elif job.status == "succeeded":
        human_result = "The provider confirmed the requested operation completed."
    elif job.status == "failed":
        if job.error_code == "operator_closed_unconfirmed":
            human_result = "An operator closed this job after a fresh provider observation. Completion remains unconfirmed; no provider command was retried."
        else:
            human_result = "The provider did not confirm completion. Review the technical error and current VM observation."
    elif job.status == "cancelled":
        human_result = "The queued operation was cancelled before provider dispatch."
    elif job.status == "queued":
        human_result = "The operation is queued and has not been dispatched yet."
    else:
        human_result = "The provider operation is in progress."
    duration_ms = None
    if job.started_at is not None:
        duration_end = job.finished_at or datetime.now(UTC)
        duration_ms = max(0, int((duration_end - job.started_at).total_seconds() * 1000))
    return VMJobRead(
        id=job.id,
        vm_id=job.vm_id,
        vm_name=vm.display_name or vm.name,
        vm_provider=vm.hypervisor.kind,
        vm_identifier=vm.identifier,
        vm_provider_available=vm.hypervisor.available,
        vm_observed_status=vm.observed_status,  # type: ignore[arg-type]
        vm_stale=vm.stale,
        vm_observed_at=vm.observed_at,
        action=job.action,  # type: ignore[arg-type]
        status=job.status,  # type: ignore[arg-type]
        attempt_count=job.attempt_count,
        request_id=job.request_id,
        state_before=job.state_before,
        state_after=job.state_after,
        result=job.result_json,
        error_code=job.error_code,
        human_result=human_result,
        duration_ms=duration_ms,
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
    vm_id: int | None = Query(default=None, gt=0),
    _: AuthContext = Depends(require_permission("jobs:read")),
    db: Session = Depends(get_session),
) -> VMJobPage:
    rows, total = repository.list_jobs(db, offset=(page - 1) * page_size, limit=page_size, status=status, vm_id=vm_id)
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


@router.post("/{job_id}/resolve-unconfirmed", response_model=VMJobRead)
def post_resolve_unconfirmed_job(
    job_id: UUID,
    payload: VMJobResolveUnconfirmed,
    request: Request,
    context: AuthContext = Depends(require_permission("vm:operate")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> VMJobRead:
    """Release an uncertain job lock without asserting that its VM action succeeded."""
    if not payload.acknowledge_unconfirmed:
        raise AuthAPIError(422, "acknowledgement_required", "Explicit unconfirmed-outcome acknowledgement is required.")
    try:
        return _job_read(service.resolve_uncertain_job(db, context.user, job_id, request_id(request)))
    except (InventoryNotFoundError, InventoryConflictError) as exc:
        raise _map_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "jobs_unavailable", "The job could not be resolved.") from exc
