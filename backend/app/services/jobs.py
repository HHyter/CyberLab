"""Durable VM lifecycle queue and bounded single-attempt worker."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from ..integrations.hypervisor_contracts import HypervisorError, LifecycleAction, ProviderKind, VMIdentity, VMState
from ..models.identity import User
from ..models.inventory import VMJob
from ..repositories import auth as auth_repository
from ..repositories import inventory as repository
from ..repositories.auth import write_auth_audit
from ..services.auth import permission_codes
from .hypervisors import HypervisorService
from .inventory import InventoryConflictError, InventoryNotFoundError

_ALLOWED_TRANSITIONS: dict[LifecycleAction, set[str]] = {
    LifecycleAction.START: {VMState.STOPPED.value},
    LifecycleAction.GRACEFUL_SHUTDOWN: {VMState.RUNNING.value},
    LifecycleAction.SUSPEND: {VMState.RUNNING.value},
    LifecycleAction.RESUME: {VMState.SUSPENDED.value, VMState.PAUSED.value},
    LifecycleAction.RESTART: {VMState.RUNNING.value},
}

DEFAULT_VM_JOB_LEASE_SECONDS = 300


def enqueue_job(
    session: Session,
    actor: User,
    vm_id: int,
    action: LifecycleAction,
    request_id: str,
    idempotency_key: str | None,
) -> VMJob:
    if idempotency_key is not None:
        idempotency_key = idempotency_key.strip()
        if not idempotency_key or len(idempotency_key) > 128 or any(ord(char) < 33 for char in idempotency_key):
            raise InventoryConflictError("The idempotency key is invalid.")
        existing_by_key = repository.idempotent_job(session, idempotency_key, lock=True)
        if existing_by_key is not None:
            if existing_by_key.vm_id == vm_id and existing_by_key.action == action.value and existing_by_key.actor_id == actor.id:
                return existing_by_key
            raise InventoryConflictError("The idempotency key has already been used for a different request.")

    vm = repository.vm_by_id(session, vm_id, lock=True)
    if vm is None:
        raise InventoryNotFoundError("Virtual machine was not found.")
    now = datetime.now(UTC)
    if vm.stale or vm.observed_at is None or now - vm.observed_at > timedelta(minutes=2):
        raise InventoryConflictError("A fresh provider observation is required before queuing an action.")
    if action.value not in vm.capabilities_json or vm.observed_status not in _ALLOWED_TRANSITIONS[action]:
        raise InventoryConflictError("The requested action is not supported for the observed VM state.")
    active = repository.existing_active_job(session, vm_id, lock=True)
    if active is not None:
        if active.action == action.value and active.status == "queued":
            return active
        raise InventoryConflictError("Another lifecycle job is active for this virtual machine.")

    job = VMJob(
        vm_id=vm.id,
        actor_id=actor.id,
        action=action.value,
        status="queued",
        attempt_count=0,
        request_id=request_id,
        idempotency_key=idempotency_key,
        state_before=vm.observed_status,
    )
    session.add(job)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise InventoryConflictError("Another lifecycle request won the concurrency check.") from exc
    write_auth_audit(
        session,
        actor_id=actor.id,
        action="vm.job.enqueue",
        entity_type="vm_job",
        entity_id=str(job.id),
        result="success",
        details={"vm_id": vm.id, "action": action.value, "state_before": vm.observed_status},
        request_id=request_id,
    )
    session.commit()
    session.refresh(job)
    return job


def cancel_job(session: Session, actor: User, job_id: UUID, request_id: str) -> VMJob:
    job = repository.job_by_id(session, job_id, lock=True)
    if job is None:
        raise InventoryNotFoundError("Job was not found.")
    if job.status != "queued":
        raise InventoryConflictError("Only a queued job can be cancelled.")
    job.status = "cancelled"
    job.finished_at = datetime.now(UTC)
    job.updated_at = job.finished_at
    write_auth_audit(
        session,
        actor_id=actor.id,
        action="vm.job.cancel",
        entity_type="vm_job",
        entity_id=str(job.id),
        result="success",
        details={"vm_id": job.vm_id},
        request_id=request_id,
    )
    session.commit()
    session.refresh(job)
    return job


def resolve_uncertain_job(session: Session, actor: User, job_id: UUID, request_id: str) -> VMJob:
    """Close an ambiguous job without claiming success or replaying its command.

    An operator must first refresh provider inventory. We require a concrete,
    successful observation made after the job became uncertain and within the
    normal two-minute lifecycle freshness window. A human acknowledgement
    remains necessary because a later external state cannot prove what the
    timed-out command did.
    """
    initial = repository.job_by_id(session, job_id)
    if initial is None:
        raise InventoryNotFoundError("Job was not found.")
    vm = repository.vm_by_id(session, initial.vm_id, lock=True)
    job = repository.job_by_id(session, job_id, lock=True)
    if job is None or vm is None or job.vm_id != vm.id:
        raise InventoryConflictError("The job target changed while it was being reconciled.")
    if job.status != "uncertain":
        raise InventoryConflictError("Only an uncertain job can be closed as unconfirmed.")

    now = datetime.now(UTC)
    observed_at = vm.observed_at
    concrete_states = {
        VMState.RUNNING.value,
        VMState.STOPPED.value,
        VMState.PAUSED.value,
        VMState.SUSPENDED.value,
    }
    if (
        vm.archived_at is not None
        or not vm.hypervisor.available
        or vm.stale
        or observed_at is None
        or observed_at.tzinfo is None
        or observed_at.utcoffset() is None
        or now - observed_at > timedelta(minutes=2)
        or observed_at > now
        or vm.observed_status not in concrete_states
        or job.finished_at is None
        or observed_at <= job.finished_at
    ):
        raise InventoryConflictError(
            "Refresh a concrete provider observation after the uncertain job before closing it."
        )

    original_result = dict(job.result_json or {})
    original_error = job.error_code
    resolved_at = now
    original_result["operator_resolution"] = {
        "kind": "closed_unconfirmed",
        "completion_confirmed": False,
        "observed_status": vm.observed_status,
        "observed_at": observed_at.isoformat(),
        "resolved_at": resolved_at.isoformat(),
    }
    job.status = "failed"
    job.error_code = "operator_closed_unconfirmed"
    job.result_json = original_result
    job.updated_at = resolved_at
    write_auth_audit(
        session,
        actor_id=actor.id,
        action="vm.job.resolve_unconfirmed",
        entity_type="vm_job",
        entity_id=str(job.id),
        result="unconfirmed",
        details={
            "vm_id": vm.id,
            "action": job.action,
            "previous_error_code": original_error,
            "observed_status": vm.observed_status,
            "observed_at": observed_at.isoformat(),
            "completion_confirmed": False,
        },
        request_id=request_id,
    )
    session.commit()
    session.refresh(job)
    return job


class VMJobWorker:
    """Claim one durable job at a time; ambiguous operations are never replayed."""

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        hypervisors: HypervisorService,
        *,
        lease_seconds: int = DEFAULT_VM_JOB_LEASE_SECONDS,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.session_factory = session_factory
        self.hypervisors = hypervisors
        self.lease_seconds = lease_seconds
        self.clock = clock or (lambda: datetime.now(UTC))

    def _check_dispatch_authorization(
        self,
        session: Session,
        *,
        job_id: UUID,
        vm_id: int,
        actor_id: int | None,
        claim_token: UUID,
        expected_state: str | None,
        renew_lease: bool = False,
    ) -> tuple[str, str]:
        """Recheck ownership, authorization and observation immediately before dispatch."""
        job = repository.job_by_id(session, job_id, lock=True)
        vm = repository.vm_by_id(session, vm_id)
        actor = auth_repository.user_by_id(session, actor_id) if actor_id is not None else None
        now = self.clock()
        if (
            job is None
            or job.status != "running"
            or job.claim_token != claim_token
            or job.lease_expires_at is None
            or job.lease_expires_at <= now
        ):
            raise HypervisorError("worker_lease_lost")
        if vm is None or actor is None or not actor.active:
            raise HypervisorError("authorization_revoked")
        if "vm:operate" not in permission_codes(actor):
            raise HypervisorError("authorization_revoked")

        observed_at = vm.observed_at
        if (
            vm.stale
            or observed_at is None
            or now - observed_at > timedelta(minutes=2)
            or vm.observed_status != expected_state
        ):
            raise HypervisorError("stale_provider_observation")

        if renew_lease:
            # Discovery may consume most of the original lease. Refresh it only
            # while this worker still owns the running job, before dispatch.
            job.lease_expires_at = now + timedelta(seconds=self.lease_seconds)
            job.updated_at = now
            session.commit()
        return vm.hypervisor.kind, vm.identifier

    async def run_once(self) -> bool:
        with self.session_factory() as session:
            now = self.clock()
            expired = repository.recover_expired_jobs(session, now)
            for expired_job in expired:
                expired_job.status = "uncertain"
                expired_job.error_code = "worker_lease_expired"
                expired_job.finished_at = now
                expired_job.lease_expires_at = None
                expired_job.updated_at = now
                expired_job.vm.stale = True
                write_auth_audit(
                    session,
                    actor_id=expired_job.actor_id,
                    action="vm.job.lease_expired",
                    entity_type="vm_job",
                    entity_id=str(expired_job.id),
                    result="uncertain",
                    details={"vm_id": expired_job.vm_id, "action": expired_job.action},
                    request_id=expired_job.request_id,
                )
            job = repository.claim_next_job(session)
            if job is None:
                session.commit()
                return False
            job.status = "running"
            job.attempt_count += 1
            claim_token = uuid4()
            job.claim_token = claim_token
            job.started_at = self.clock()
            job.lease_expires_at = job.started_at + timedelta(seconds=self.lease_seconds)
            job.updated_at = job.started_at
            job_id = job.id
            vm_id = job.vm_id
            action = LifecycleAction(job.action)
            expected_state = job.state_before
            actor_id = job.actor_id
            request_id = job.request_id
            session.commit()

        status = "failed"
        after_state: str | None = None
        after_raw_state: str | None = None
        error_code: str | None = None
        result_json: dict[str, str] | None = None
        provider_command_attempted = False
        try:
            with self.session_factory() as session:
                provider_kind, identifier = self._check_dispatch_authorization(
                    session,
                    job_id=job_id,
                    vm_id=vm_id,
                    actor_id=actor_id,
                    claim_token=claim_token,
                    expected_state=expected_state,
                )

            # The service performs the last read-only provider discovery and
            # forwards this callback. Adapters invoke it after target/executable
            # validation and immediately before the CLI runner.
            def recheck_before_dispatch() -> None:
                nonlocal provider_command_attempted
                with self.session_factory() as session:
                    self._check_dispatch_authorization(
                        session,
                        job_id=job_id,
                        vm_id=vm_id,
                        actor_id=actor_id,
                        claim_token=claim_token,
                        expected_state=expected_state,
                        renew_lease=True,
                    )
                provider_command_attempted = True

            outcome = await self.hypervisors.perform(
                VMIdentity(ProviderKind(provider_kind), identifier),
                action,
                expected_state=expected_state,
                before_dispatch=recheck_before_dispatch,
            )
            after_state = outcome.state.value
            after_raw_state = outcome.raw_state
            result_json = {"completed": str(outcome.completed).lower()}
            if not outcome.completed:
                result_json["phase"] = "state_verification"
            if outcome.error_code:
                error_code = outcome.error_code
            if outcome.completed:
                status = "succeeded"
            else:
                status = "uncertain"
                error_code = error_code or "state_verification_pending"
        except HypervisorError as exc:
            error_code = exc.code
            # Provider timeouts and post-dispatch verification failures may have
            # changed the external VM even when the client did not see success.
            status = "uncertain" if exc.code in {"provider_timeout", "state_verification_pending"} else "failed"
            if status == "uncertain":
                result_json = {
                    "phase": "provider_command_timeout" if exc.code == "provider_timeout" and provider_command_attempted
                    else "dispatch_attempted_unknown" if provider_command_attempted
                    else "pre_dispatch_unknown"
                }
        except Exception:
            status = "uncertain"
            error_code = "worker_result_unknown"
            result_json = {
                "phase": "dispatch_attempted_unknown" if provider_command_attempted else "pre_dispatch_unknown"
            }

        with self.session_factory() as session:
            job = repository.job_by_id(session, job_id, lock=True)
            if job is None or job.status != "running":
                return True
            vm = repository.vm_by_id(session, vm_id, lock=True)
            job.status = status
            job.state_after = after_state
            job.error_code = error_code
            job.result_json = result_json
            job.finished_at = self.clock()
            job.lease_expires_at = None
            job.updated_at = job.finished_at
            if vm is not None:
                if status == "succeeded" and after_state is not None:
                    vm.observed_status = after_state
                    vm.raw_state = (after_raw_state or after_state)[:120]
                    vm.observed_at = job.finished_at
                    vm.last_seen_at = job.finished_at
                    vm.stale = False
                elif status == "uncertain":
                    vm.stale = True
            write_auth_audit(
                session,
                actor_id=actor_id,
                action="vm.job.complete",
                entity_type="vm_job",
                entity_id=str(job.id),
                result=status,
                details={"vm_id": vm_id, "action": action.value, "error_code": error_code},
                request_id=request_id,
            )
            session.commit()
        return True

    async def serve(self, stop: asyncio.Event, *, idle_seconds: float = 1.0) -> None:
        failures = 0
        while not stop.is_set():
            try:
                claimed = await self.run_once()
            except Exception:
                # Never replay a dispatched external mutation; back off only
                # the worker loop when database/loop work cannot proceed.
                claimed = False
                failures = min(failures + 1, 5)
                delay = min(30.0, idle_seconds * (2**failures))
            else:
                failures = 0
                delay = 0.0 if claimed else idle_seconds
            if delay:
                try:
                    await asyncio.wait_for(stop.wait(), timeout=delay)
                except TimeoutError:
                    pass
