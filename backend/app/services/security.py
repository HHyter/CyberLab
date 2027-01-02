"""Transactional security collection, policy effects, and analyst workflows."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..events.notifications import notification_hub
from ..integrations.wazuh import MISSING_ALERT_SOURCE_GENERATION, AgentObservation, ParseResult, normalize_alert
from ..models.identity import Role, User
from ..models.security import (
    Incident,
    IncidentAlert,
    IncidentComment,
    IncidentHistory,
    Notification,
    NotificationPreference,
    SecurityAgent,
    SecurityAlert,
    SecurityCheckpoint,
    SecurityPolicy,
    SecurityQuarantine,
)
from ..repositories import security as repository
from ..repositories.auth import write_auth_audit


class SecurityOperationError(ValueError):
    def __init__(self, status_code: int, code: str, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(message)


class CheckpointConflict(SecurityOperationError):
    def __init__(self):
        super().__init__(409, "checkpoint_conflict", "Another collector advanced the source checkpoint.")


class SourceGenerationGap(SecurityOperationError):
    def __init__(self):
        super().__init__(409, "source_generation_gap", "Alert ingestion is paused until the source gap is reviewed.")


logger = logging.getLogger(__name__)


def sync_agents(db: Session, manager_key: str, observations: list[AgentObservation], *, actor: User | None = None, request_id: str | None = None) -> int:
    now = datetime.now(UTC)
    unique_observations = {
        item.external_id: item
        for item in observations
        if item.external_id and len(item.external_id) <= 64 and item.name.strip()
    }
    if unique_observations:
        rows = [
            {
                "manager_key": manager_key,
                "external_id": item.external_id,
                "name": item.name.strip()[:253],
                "status": item.status if item.status in {"active", "disconnected", "pending", "never_connected", "unknown"} else "unknown",
                "last_seen_at": item.last_seen_at,
                "observed_at": now,
                "manager_version": item.manager_version[:40] if item.manager_version else None,
            }
            for item in unique_observations.values()
        ]
        statement = pg_insert(SecurityAgent).values(rows)
        statement = statement.on_conflict_do_update(
            index_elements=[SecurityAgent.manager_key, SecurityAgent.external_id],
            set_={
                "name": statement.excluded.name,
                "status": statement.excluded.status,
                "last_seen_at": statement.excluded.last_seen_at,
                "observed_at": statement.excluded.observed_at,
                "manager_version": statement.excluded.manager_version,
                "updated_at": now,
            },
        )
        db.execute(statement)
    if actor:
        write_auth_audit(
            db,
            actor_id=actor.id,
            action="security.agents.sync",
            entity_type="security_agent",
            entity_id=manager_key,
            result="success",
            details={"observed_count": len(unique_observations)},
            request_id=request_id,
        )
    db.commit()
    return len(unique_observations)


def map_agent_asset(db: Session, actor: User, agent_id: int, asset_id: int | None, request_id: str | None) -> SecurityAgent:
    agent = repository.agent_by_id(db, agent_id, for_update=True)
    if agent is None:
        raise SecurityOperationError(404, "not_found", "The security agent was not found.")
    if asset_id is not None:
        asset = repository.asset_by_id(db, asset_id)
        if asset is None or asset.archived_at is not None:
            raise SecurityOperationError(404, "asset_not_found", "The active asset was not found.")
    previous = agent.asset_id
    agent.asset_id = asset_id
    db.flush()
    write_auth_audit(
        db,
        actor_id=actor.id,
        action="security.agent.asset_map",
        entity_type="security_agent",
        entity_id=str(agent.id),
        result="success",
        details={"previous_asset_id": previous, "asset_id": asset_id},
        request_id=request_id,
    )
    db.commit()
    return agent


def triage_alert(db: Session, actor: User, alert_id: int, status: str, reason: str | None, request_id: str | None) -> SecurityAlert:
    alert = repository.alert_by_id(db, alert_id, for_update=True)
    if alert is None:
        raise SecurityOperationError(404, "not_found", "The security alert was not found.")
    if alert.triage_status != "open":
        raise SecurityOperationError(409, "already_triaged", "Only an open alert can be triaged.")
    alert.triage_status = status
    write_auth_audit(
        db,
        actor_id=actor.id,
        action="security.alert.triage",
        entity_type="security_alert",
        entity_id=str(alert.id),
        result="success",
        details={"status": status, "reason": reason[:1000] if reason else None},
        request_id=request_id,
    )
    db.commit()
    return alert


def create_policy(db: Session, actor: User, values: dict[str, Any], request_id: str | None) -> SecurityPolicy:
    policy = SecurityPolicy(**values, created_by=actor.id, updated_by=actor.id)
    db.add(policy)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise SecurityOperationError(409, "duplicate_policy", "A policy with that name already exists.") from exc
    write_auth_audit(
        db,
        actor_id=actor.id,
        action="security.policy.create",
        entity_type="security_policy",
        entity_id=str(policy.id),
        result="success",
        details={"min_rule_level": policy.min_rule_level, "enabled": policy.enabled, "auto_incident": policy.auto_incident},
        request_id=request_id,
    )
    db.commit()
    return policy


def update_policy(db: Session, actor: User, policy_id: int, values: dict[str, Any], request_id: str | None) -> SecurityPolicy:
    policy = repository.policy_by_id(db, policy_id, for_update=True)
    if policy is None:
        raise SecurityOperationError(404, "not_found", "The security policy was not found.")
    changes: dict[str, object] = {}
    for key, value in values.items():
        if key in {"description", "min_rule_level", "enabled", "auto_incident"} and getattr(policy, key) != value:
            setattr(policy, key, value)
            changes[key] = value
    if not changes:
        raise SecurityOperationError(409, "no_change", "The policy already has those values.")
    policy.updated_by = actor.id
    policy.updated_at = datetime.now(UTC)
    write_auth_audit(
        db,
        actor_id=actor.id,
        action="security.policy.update",
        entity_type="security_policy",
        entity_id=str(policy.id),
        result="success",
        details={"changed_fields": sorted(changes)},
        request_id=request_id,
    )
    db.commit()
    return policy


def create_incident(db: Session, actor: User, values: dict[str, Any], request_id: str | None) -> Incident:
    alert_id = values.pop("alert_id", None)
    if alert_id is not None and repository.alert_by_id(db, alert_id) is None:
        raise SecurityOperationError(404, "alert_not_found", "The security alert was not found.")
    incident = Incident(**values, creator_id=actor.id, status="open", version=1)
    db.add(incident)
    try:
        db.flush()
        if alert_id is not None:
            db.add(IncidentAlert(incident_id=incident.id, alert_id=alert_id, linked_by=actor.id))
        db.add(
            IncidentHistory(
                incident_id=incident.id,
                actor_id=actor.id,
                action="created",
                from_status=None,
                to_status="open",
                reason=None,
                details_json={"alert_id": alert_id} if alert_id is not None else None,
            )
        )
        write_auth_audit(
            db,
            actor_id=actor.id,
            action="security.incident.create",
            entity_type="incident",
            entity_id=str(incident.id),
            result="success",
            details={"priority": incident.priority, "alert_id": alert_id},
            request_id=request_id,
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise SecurityOperationError(409, "incident_conflict", "The incident could not be created with the supplied links.") from exc
    return incident


def update_incident(db: Session, actor: User, incident_id: int, values: dict[str, Any], request_id: str | None) -> Incident:
    incident = repository.incident_by_id(db, incident_id, for_update=True)
    if incident is None:
        raise SecurityOperationError(404, "not_found", "The incident was not found.")
    changed: dict[str, Any] = {}
    for field in ("title", "description", "priority"):
        if field in values and getattr(incident, field) != values[field]:
            setattr(incident, field, values[field])
            changed[field] = values[field]
    if not changed:
        raise SecurityOperationError(409, "no_change", "The incident already has those values.")
    incident.version += 1
    incident.updated_at = datetime.now(UTC)
    db.add(
        IncidentHistory(
            incident_id=incident.id,
            actor_id=actor.id,
            action="updated",
            from_status=incident.status,
            to_status=incident.status,
            details_json={"fields": sorted(changed)},
        )
    )
    write_auth_audit(
        db,
        actor_id=actor.id,
        action="security.incident.update",
        entity_type="incident",
        entity_id=str(incident.id),
        result="success",
        details={"fields": sorted(changed)},
        request_id=request_id,
    )
    db.commit()
    return incident


def assign_incident(db: Session, actor: User, incident_id: int, assignee_id: int | None, request_id: str | None) -> Incident:
    incident = repository.incident_by_id(db, incident_id, for_update=True)
    if incident is None:
        raise SecurityOperationError(404, "not_found", "The incident was not found.")
    assignee = None
    if assignee_id is not None:
        assignee = db.scalar(select(User).where(User.id == assignee_id, User.active.is_(True)))
        if assignee is None or assignee.role.name not in {"admin", "analyst"}:
            raise SecurityOperationError(422, "invalid_assignee", "The assignee must be an active analyst or administrator.")
    previous = incident.assignee_id
    if previous == assignee_id:
        raise SecurityOperationError(409, "no_change", "The incident already has that assignee.")
    incident.assignee_id = assignee_id
    incident.version += 1
    incident.updated_at = datetime.now(UTC)
    db.add(
        IncidentHistory(
            incident_id=incident.id,
            actor_id=actor.id,
            action="assigned",
            from_status=incident.status,
            to_status=incident.status,
            reason=None,
            details_json={"previous_assignee_id": previous, "assignee_id": assignee_id},
        )
    )
    write_auth_audit(
        db,
        actor_id=actor.id,
        action="security.incident.assign",
        entity_type="incident",
        entity_id=str(incident.id),
        result="success",
        details={"previous_assignee_id": previous, "assignee_id": assignee_id},
        request_id=request_id,
    )
    db.commit()
    return incident


def add_incident_comment(db: Session, actor: User, incident_id: int, body: str, request_id: str | None) -> IncidentComment:
    incident = repository.incident_by_id(db, incident_id, for_update=True)
    if incident is None:
        raise SecurityOperationError(404, "not_found", "The incident was not found.")
    comment = IncidentComment(incident_id=incident.id, user_id=actor.id, body=body.strip())
    db.add(comment)
    db.flush()
    db.add(
        IncidentHistory(
            incident_id=incident.id,
            actor_id=actor.id,
            action="commented",
            from_status=incident.status,
            to_status=incident.status,
            reason=None,
            details_json={"comment_id": comment.id},
        )
    )
    write_auth_audit(
        db,
        actor_id=actor.id,
        action="security.incident.comment",
        entity_type="incident",
        entity_id=str(incident.id),
        result="success",
        details={"comment_id": comment.id},
        request_id=request_id,
    )
    db.commit()
    return comment


def link_alert(db: Session, actor: User, incident_id: int, alert_id: int, request_id: str | None) -> None:
    incident = repository.incident_by_id(db, incident_id, for_update=True)
    if incident is None:
        raise SecurityOperationError(404, "incident_not_found", "The incident was not found.")
    if repository.alert_by_id(db, alert_id) is None:
        raise SecurityOperationError(404, "alert_not_found", "The security alert was not found.")
    if db.get(IncidentAlert, (incident_id, alert_id)) is not None:
        raise SecurityOperationError(409, "already_linked", "The alert is already linked to this incident.")
    db.add(IncidentAlert(incident_id=incident_id, alert_id=alert_id, linked_by=actor.id))
    incident.version += 1
    db.add(
        IncidentHistory(
            incident_id=incident.id,
            actor_id=actor.id,
            action="alert_linked",
            from_status=incident.status,
            to_status=incident.status,
            details_json={"alert_id": alert_id},
        )
    )
    write_auth_audit(
        db,
        actor_id=actor.id,
        action="security.incident.link_alert",
        entity_type="incident",
        entity_id=str(incident_id),
        result="success",
        details={"alert_id": alert_id},
        request_id=request_id,
    )
    db.commit()


def transition_incident(
    db: Session,
    actor: User,
    incident_id: int,
    to_status: str,
    resolution: str | None,
    reason: str | None,
    request_id: str | None,
) -> Incident:
    incident = repository.incident_by_id(db, incident_id, for_update=True)
    if incident is None:
        raise SecurityOperationError(404, "not_found", "The incident was not found.")
    current = incident.status
    valid = {
        ("open", "investigating"),
        ("investigating", "resolved"),
        ("resolved", "closed"),
        ("resolved", "open"),
        ("closed", "open"),
    }
    if (current, to_status) not in valid:
        _audit_transition_failure(db, actor, incident, to_status, request_id, "invalid_transition")
        raise SecurityOperationError(409, "invalid_transition", f"Transition from {current} to {to_status} is not allowed.")
    if to_status == "resolved" and not (resolution and resolution.strip()):
        _audit_transition_failure(db, actor, incident, to_status, request_id, "resolution_required")
        raise SecurityOperationError(422, "resolution_required", "A resolution is required before resolving an incident.")
    if current in {"resolved", "closed"} and to_status == "open" and not (reason and reason.strip()):
        _audit_transition_failure(db, actor, incident, to_status, request_id, "reopen_reason_required")
        raise SecurityOperationError(422, "reopen_reason_required", "A reason is required to reopen an incident.")

    now = datetime.now(UTC)
    incident.status = to_status
    incident.version += 1
    incident.updated_at = now
    if to_status == "resolved":
        incident.resolution = resolution.strip() if resolution else None
        incident.resolved_at = now
        incident.closed_at = None
    elif to_status == "closed":
        incident.closed_at = now
    elif to_status == "open":
        incident.resolved_at = None
        incident.closed_at = None
    history_reason = reason or resolution
    db.add(
        IncidentHistory(
            incident_id=incident.id,
            actor_id=actor.id,
            action="transitioned",
            from_status=current,
            to_status=to_status,
            reason=history_reason[:2000] if history_reason else None,
            details_json={"version": incident.version},
        )
    )
    write_auth_audit(
        db,
        actor_id=actor.id,
        action="security.incident.transition",
        entity_type="incident",
        entity_id=str(incident.id),
        result="success",
        details={"from_status": current, "to_status": to_status, "version": incident.version},
        request_id=request_id,
    )
    db.commit()
    return incident


def _audit_transition_failure(
    db: Session, actor: User, incident: Incident, target_status: str, request_id: str | None, reason_code: str
) -> None:
    write_auth_audit(
        db,
        actor_id=actor.id,
        action="security.incident.transition",
        entity_type="incident",
        entity_id=str(incident.id),
        result="failure",
        details={"from_status": incident.status, "to_status": target_status, "reason": reason_code},
        request_id=request_id,
    )
    db.commit()


def persist_initial_checkpoint(db: Session, manager_key: str, source_generation: str, byte_offset: int,
                               file_size: int, initial_history_skipped: bool) -> bool:
    checkpoint = db.scalar(
        select(SecurityCheckpoint).where(SecurityCheckpoint.manager_key == manager_key).with_for_update()
    )
    if checkpoint is not None and checkpoint.source_generation is not None:
        return False
    if checkpoint is None:
        checkpoint = SecurityCheckpoint(manager_key=manager_key)
        db.add(checkpoint)
    checkpoint.source_generation = source_generation
    checkpoint.byte_offset = byte_offset
    checkpoint.observed_file_size = file_size
    checkpoint.source_status = "healthy"
    checkpoint.error_code = None
    checkpoint.gap_detected = False
    checkpoint.initial_history_skipped = initial_history_skipped
    checkpoint.discard_until_newline = False
    checkpoint.pending_line_start = None
    checkpoint.pending_line_bytes = 0
    checkpoint.pending_line_digest = None
    checkpoint.updated_at = datetime.now(UTC)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return False
    return True


def initialize_checkpoint_skipping_existing_history(
    db: Session,
    *,
    manager_key: str,
    source_generation: str,
    file_size: int,
) -> bool:
    """Anchor a missing-source sentinel at EOF without importing old alerts.

    This is an explicit one-time operational action. It only replaces the exact
    zero-offset missing-file sentinel, and only while no alert or quarantine
    has been persisted for the manager. The caller must obtain the source
    generation and EOF using the pinned, read-only SFTP source.
    """
    generation_prefix = "sftp-v3:first-line-sha256:"
    digest = source_generation.removeprefix(generation_prefix)
    if (
        not manager_key
        or file_size <= 0
        or not source_generation.startswith(generation_prefix)
        or len(digest) != 64
        or any(character not in "0123456789abcdef" for character in digest)
    ):
        return False

    checkpoint = db.scalar(
        select(SecurityCheckpoint)
        .where(SecurityCheckpoint.manager_key == manager_key)
        .with_for_update()
    )
    if checkpoint is None:
        return False
    if not is_empty_missing_source_checkpoint(
        source_generation=checkpoint.source_generation,
        byte_offset=checkpoint.byte_offset,
        observed_file_size=checkpoint.observed_file_size,
        source_status=checkpoint.source_status,
        error_code=checkpoint.error_code,
        gap_detected=checkpoint.gap_detected,
        initial_history_skipped=checkpoint.initial_history_skipped,
        discard_until_newline=checkpoint.discard_until_newline,
        pending_line_start=checkpoint.pending_line_start,
        pending_line_bytes=checkpoint.pending_line_bytes,
        pending_line_digest=checkpoint.pending_line_digest,
    ):
        return False
    existing_alert = db.scalar(
        select(SecurityAlert.id).where(SecurityAlert.manager_key == manager_key).limit(1)
    )
    existing_quarantine = db.scalar(
        select(SecurityQuarantine.id).where(SecurityQuarantine.manager_key == manager_key).limit(1)
    )
    if existing_alert is not None or existing_quarantine is not None:
        return False

    checkpoint.source_generation = source_generation
    checkpoint.byte_offset = file_size
    checkpoint.observed_file_size = file_size
    checkpoint.source_status = "healthy"
    checkpoint.error_code = None
    checkpoint.gap_detected = False
    checkpoint.initial_history_skipped = True
    checkpoint.discard_until_newline = False
    checkpoint.pending_line_start = None
    checkpoint.pending_line_bytes = 0
    checkpoint.pending_line_digest = None
    checkpoint.updated_at = datetime.now(UTC)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return False
    return True


def rebaseline_gap_checkpoint_at_eof(
    db: Session,
    *,
    manager_key: str,
    expected_generation: str,
    expected_offset: int,
    source_generation: str,
    file_size: int,
) -> bool:
    """Resume after an explicit source gap by skipping to a verified EOF.

    Unlike initial baseline creation, this operation permits existing alerts and
    quarantine rows and preserves them. It only updates the checkpoint after a
    caller has verified a stable read-only source generation and EOF.
    """
    generation_prefix = "sftp-v3:first-line-sha256:"
    digest = source_generation.removeprefix(generation_prefix)
    if (
        not manager_key
        or expected_offset < 0
        or file_size <= 0
        or not source_generation.startswith(generation_prefix)
        or len(digest) != 64
        or any(character not in "0123456789abcdef" for character in digest)
    ):
        return False

    try:
        db.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:manager_key, 0))"),
            {"manager_key": manager_key},
        )
        checkpoint = db.scalar(
            select(SecurityCheckpoint)
            .where(SecurityCheckpoint.manager_key == manager_key)
            .with_for_update()
        )
        if (
            checkpoint is None
            or checkpoint.source_generation != expected_generation
            or checkpoint.byte_offset != expected_offset
            or checkpoint.source_status != "gap"
            or not checkpoint.gap_detected
            or not checkpoint.initial_history_skipped
            or checkpoint.discard_until_newline
            or checkpoint.pending_line_start is not None
            or checkpoint.pending_line_bytes != 0
            or checkpoint.pending_line_digest is not None
        ):
            db.rollback()
            return False

        checkpoint.source_generation = source_generation
        checkpoint.byte_offset = file_size
        checkpoint.observed_file_size = file_size
        checkpoint.source_status = "healthy"
        checkpoint.error_code = None
        checkpoint.gap_detected = False
        checkpoint.initial_history_skipped = True
        checkpoint.discard_until_newline = False
        checkpoint.pending_line_start = None
        checkpoint.pending_line_bytes = 0
        checkpoint.pending_line_digest = None
        checkpoint.updated_at = datetime.now(UTC)
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise


def rebaseline_unavailable_checkpoint_at_eof(
    db: Session,
    *,
    manager_key: str,
    expected_generation: str,
    expected_offset: int,
    expected_observed_file_size: int,
    expected_alert_count: int,
    expected_quarantine_count: int,
    source_generation: str,
    file_size: int,
) -> bool:
    """Skip an unavailable source's unseen history without changing stored rows.

    This is an explicit operational recovery for a non-gap ``source_unavailable``
    checkpoint. The caller must hold the collector advisory lock and provide two
    matching metadata-only EOF observations from the pinned SFTP source.
    Existing alerts and quarantine rows are preserved and their expected counts
    are rechecked in the same transaction before the checkpoint is advanced.
    """
    generation_prefix = "sftp-v3:first-line-sha256:"
    digest = source_generation.removeprefix(generation_prefix)
    if (
        not manager_key
        or not expected_generation
        or expected_offset < 0
        or expected_observed_file_size < expected_offset
        or expected_alert_count < 0
        or expected_quarantine_count < 0
        or file_size <= 0
        or not source_generation.startswith(generation_prefix)
        or len(digest) != 64
        or any(character not in "0123456789abcdef" for character in digest)
    ):
        return False

    try:
        db.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:manager_key, 0))"),
            {"manager_key": manager_key},
        )
        checkpoint = db.scalar(
            select(SecurityCheckpoint)
            .where(SecurityCheckpoint.manager_key == manager_key)
            .with_for_update()
        )
        if (
            checkpoint is None
            or checkpoint.source_generation != expected_generation
            or checkpoint.byte_offset != expected_offset
            or checkpoint.observed_file_size != expected_observed_file_size
            or checkpoint.source_status != "degraded"
            or checkpoint.error_code != "source_unavailable"
            or checkpoint.gap_detected
            or not checkpoint.initial_history_skipped
            or checkpoint.discard_until_newline
            or checkpoint.pending_line_start is not None
            or checkpoint.pending_line_bytes != 0
            or checkpoint.pending_line_digest is not None
        ):
            db.rollback()
            return False

        alert_count = db.scalar(
            select(func.count())
            .select_from(SecurityAlert)
            .where(SecurityAlert.manager_key == manager_key)
        )
        quarantine_count = db.scalar(
            select(func.count())
            .select_from(SecurityQuarantine)
            .where(SecurityQuarantine.manager_key == manager_key)
        )
        if alert_count != expected_alert_count or quarantine_count != expected_quarantine_count:
            db.rollback()
            return False

        checkpoint.source_generation = source_generation
        checkpoint.byte_offset = file_size
        checkpoint.observed_file_size = file_size
        checkpoint.source_status = "healthy"
        checkpoint.error_code = None
        checkpoint.gap_detected = False
        checkpoint.initial_history_skipped = True
        checkpoint.discard_until_newline = False
        checkpoint.pending_line_start = None
        checkpoint.pending_line_bytes = 0
        checkpoint.pending_line_digest = None
        checkpoint.updated_at = datetime.now(UTC)
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise


def is_empty_missing_source_checkpoint(
    *,
    source_generation: str | None,
    byte_offset: int,
    observed_file_size: int | None,
    source_status: str,
    error_code: str | None,
    gap_detected: bool,
    initial_history_skipped: bool,
    discard_until_newline: bool = False,
    pending_line_start: int | None = None,
    pending_line_bytes: int = 0,
    pending_line_digest: str | None = None,
) -> bool:
    """Recognize only an empty missing-source cursor, including its recoverable poll failure."""
    status_is_initial_or_unavailable = (source_status == "healthy" and error_code is None) or (
        source_status == "degraded" and error_code == "source_unavailable"
    )
    return (
        source_generation == MISSING_ALERT_SOURCE_GENERATION
        and byte_offset == 0
        and observed_file_size == 0
        and status_is_initial_or_unavailable
        and not gap_detected
        and not initial_history_skipped
        and not discard_until_newline
        and pending_line_start is None
        and pending_line_bytes == 0
        and pending_line_digest is None
    )


def persist_collector_batch(
    db: Session,
    *,
    manager_key: str,
    expected_generation: str,
    expected_offset: int,
    source_generation: str,
    file_size: int,
    parse_result: ParseResult,
    gap_detected: bool,
) -> dict[str, int]:
    """Commit alerts, quarantine outcomes, automatic effects, and cursor together."""
    try:
        notifications_to_publish: list[Notification] = []
        db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:manager_key, 0))"), {"manager_key": manager_key})
        checkpoint = db.scalar(
            select(SecurityCheckpoint).where(SecurityCheckpoint.manager_key == manager_key).with_for_update()
        )
        if checkpoint is None or checkpoint.source_generation != expected_generation or checkpoint.byte_offset != expected_offset:
            raise CheckpointConflict()
        if gap_detected or checkpoint.gap_detected or checkpoint.source_status == "gap":
            raise SourceGenerationGap()

        new_quarantine = 0
        for item in parse_result.quarantined:
            statement = (
                pg_insert(SecurityQuarantine)
                .values(
                    manager_key=manager_key,
                    source_generation=source_generation,
                    offset_start=item.offset_start,
                    offset_end=item.offset_end,
                    digest_sha256=item.digest_sha256,
                    reason=item.reason,
                )
                .on_conflict_do_nothing(
                    index_elements=[
                        SecurityQuarantine.manager_key,
                        SecurityQuarantine.source_generation,
                        SecurityQuarantine.offset_start,
                        SecurityQuarantine.offset_end,
                    ]
                )
                .returning(SecurityQuarantine.id)
            )
            if db.scalar(statement) is not None:
                new_quarantine += 1

        new_alerts = 0
        automatic_incidents = 0
        for line in parse_result.records:
            normalized = normalize_alert(line.value, fallback_digest=line.raw_sha256)
            if normalized is None:
                continue
            agent = None
            if normalized["agent_external_id"]:
                agent = db.scalar(
                    select(SecurityAgent.id).where(
                        SecurityAgent.manager_key == manager_key,
                        SecurityAgent.external_id == normalized["agent_external_id"],
                    )
                )
            statement = (
                pg_insert(SecurityAlert)
                .values(
                    manager_key=manager_key,
                    external_id=normalized["external_id"],
                    agent_id=agent,
                    agent_external_id=normalized["agent_external_id"],
                    agent_name=normalized["agent_name"],
                    rule_id=normalized["rule_id"],
                    rule_level=normalized["rule_level"],
                    severity=normalized["severity"],
                    description=normalized["description"],
                    source_ip=normalized["source_ip"],
                    target_ip=normalized["target_ip"],
                    event_at=normalized["event_at"],
                    raw_json=line.value,
                    raw_sha256=line.raw_sha256,
                    source_generation=source_generation,
                    source_offset_start=line.offset_start,
                    source_offset_end=line.offset_end,
                )
                .on_conflict_do_nothing(index_elements=[SecurityAlert.manager_key, SecurityAlert.external_id])
                .returning(SecurityAlert.id)
            )
            alert_id = db.scalar(statement)
            if alert_id is None:
                continue
            new_alerts += 1
            created_incident, notifications = _create_policy_effects(
                db, manager_key, alert_id, normalized["severity"], normalized["rule_level"], normalized["description"]
            )
            if created_incident:
                automatic_incidents += 1
                notifications_to_publish.extend(notifications)

        checkpoint.source_generation = source_generation
        checkpoint.byte_offset = parse_result.next_offset
        checkpoint.observed_file_size = file_size
        checkpoint.source_status = "gap" if gap_detected or checkpoint.gap_detected else "healthy"
        checkpoint.gap_detected = checkpoint.gap_detected or gap_detected
        checkpoint.error_code = "source_gap" if checkpoint.gap_detected else None
        checkpoint.discard_until_newline = parse_result.discard_until_newline
        checkpoint.pending_line_start = parse_result.pending_line_start
        checkpoint.pending_line_bytes = parse_result.pending_line_bytes
        checkpoint.pending_line_digest = parse_result.pending_line_digest
        checkpoint.updated_at = datetime.now(UTC)
        db.commit()
        for notification in notifications_to_publish:
            try:
                notification_hub.publish(notification)
            except Exception:
                # Durable notification rows remain recoverable via REST after a dispatch failure.
                logger.warning("Committed notification signal could not be dispatched.")
        return {"alerts": new_alerts, "quarantined": new_quarantine, "incidents": automatic_incidents}
    except Exception:
        db.rollback()
        raise


def persist_source_generation_gap(
    db: Session,
    *,
    manager_key: str,
    expected_generation: str,
    expected_offset: int,
    observed_file_size: int,
) -> None:
    """Record a discontinuity without consuming or importing any bytes from the new source."""
    try:
        db.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:manager_key, 0))"),
            {"manager_key": manager_key},
        )
        checkpoint = db.scalar(
            select(SecurityCheckpoint).where(SecurityCheckpoint.manager_key == manager_key).with_for_update()
        )
        if checkpoint is None or checkpoint.source_generation != expected_generation or checkpoint.byte_offset != expected_offset:
            raise CheckpointConflict()
        checkpoint.source_status = "gap"
        checkpoint.error_code = "source_gap"
        checkpoint.gap_detected = True
        checkpoint.observed_file_size = observed_file_size
        checkpoint.updated_at = datetime.now(UTC)
        db.commit()
    except Exception:
        db.rollback()
        raise


def _create_policy_effects(
    db: Session, manager_key: str, alert_id: int, severity: str, rule_level: int | None, description: str
) -> tuple[bool, list[Notification]]:
    if rule_level is None or rule_level < 0 or rule_level > 15:
        return False, []
    policy = db.scalar(
        select(SecurityPolicy)
        .where(
            SecurityPolicy.enabled.is_(True),
            SecurityPolicy.auto_incident.is_(True),
            SecurityPolicy.min_rule_level <= rule_level,
        )
        .order_by(SecurityPolicy.min_rule_level.desc(), SecurityPolicy.id)
        .limit(1)
    )
    if policy is None:
        return False, []
    title = " ".join(description.split())[:230] or f"Wazuh alert {alert_id}"
    incident = Incident(
        title=title,
        description=f"Automatically created from Wazuh alert {alert_id}. Review the source evidence.",
        priority=severity if severity in {"low", "medium", "high", "critical"} else "unknown",
        status="open",
        auto_alert_id=alert_id,
        trigger_policy_id=policy.id,
        version=1,
    )
    db.add(incident)
    db.flush()
    db.add(IncidentAlert(incident_id=incident.id, alert_id=alert_id))
    db.add(
        IncidentHistory(
            incident_id=incident.id,
            actor_id=None,
            action="auto_created",
            from_status=None,
            to_status="open",
            reason=None,
            details_json={"policy_id": policy.id, "alert_id": alert_id, "manager_key": manager_key},
        )
    )
    write_auth_audit(
        db,
        actor_id=None,
        action="security.incident.auto_create",
        entity_type="incident",
        entity_id=str(incident.id),
        result="success",
        details={"policy_id": policy.id, "alert_id": alert_id},
        request_id=None,
    )
    recipients = db.execute(
        select(User.id, NotificationPreference.min_severity)
        .join(Role, User.role_id == Role.id)
        .outerjoin(NotificationPreference, NotificationPreference.user_id == User.id)
        .where(User.active.is_(True), Role.name.in_(["admin", "analyst"]))
    ).all()
    rank = {"low": 1, "medium": 2, "high": 3, "critical": 4}
    payload = {"incident_id": incident.id, "title": title, "alert_id": alert_id, "severity": severity}
    notifications: list[Notification] = []
    for user_id, minimum in recipients:
        if severity in rank and rank[severity] < rank.get(minimum or "low", 1):
            continue
        notification = Notification(
                user_id=user_id,
                incident_id=incident.id,
                alert_id=alert_id,
                kind="incident.created",
                event_key=f"incident:{incident.id}:created",
                payload_json=payload,
            )
        db.add(notification)
        notifications.append(notification)
    db.flush()
    return True, notifications
