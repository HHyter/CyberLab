"""Persisted Wazuh observations, immutable alert evidence, and incident workflow."""

from datetime import UTC, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import INET, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database.base import Base


def utc_now() -> datetime:
    return datetime.now(UTC)


class SecurityAgent(Base):
    __tablename__ = "security_agents"
    __table_args__ = (
        UniqueConstraint("manager_key", "external_id", name="uq_security_agents_manager_external"),
        CheckConstraint(
            "status IN ('active', 'disconnected', 'pending', 'never_connected', 'unknown')",
            name="ck_security_agents_status_supported",
        ),
        Index("ix_security_agents_status", "status"),
        Index("ix_security_agents_asset", "asset_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    manager_key: Mapped[str] = mapped_column(String(64), nullable=False)
    external_id: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(253), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="unknown", server_default="unknown")
    asset_id: Mapped[int | None] = mapped_column(ForeignKey("assets.id", ondelete="SET NULL"), nullable=True)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    manager_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=utc_now
    )
    asset = relationship("Asset", lazy="joined")


class SecurityAlert(Base):
    __tablename__ = "security_alerts"
    __table_args__ = (
        UniqueConstraint("manager_key", "external_id", name="uq_security_alerts_manager_external"),
        CheckConstraint("rule_level IS NULL OR rule_level BETWEEN 0 AND 16", name="ck_security_alerts_rule_level_range"),
        CheckConstraint("severity IN ('low', 'medium', 'high', 'critical', 'unknown')", name="ck_security_alerts_severity"),
        CheckConstraint(
            "triage_status IN ('open', 'acknowledged', 'false_positive')", name="ck_security_alerts_triage_status"
        ),
        CheckConstraint("source_offset_start >= 0 AND source_offset_end >= source_offset_start", name="ck_security_alerts_offsets"),
        Index("ix_security_alerts_event", "event_at", "id"),
        Index("ix_security_alerts_triage_event", "triage_status", "event_at"),
        Index("ix_security_alerts_agent_event", "agent_id", "event_at"),
        Index("ix_security_alerts_severity_event", "severity", "event_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    manager_key: Mapped[str] = mapped_column(String(64), nullable=False)
    external_id: Mapped[str] = mapped_column(String(180), nullable=False)
    agent_id: Mapped[int | None] = mapped_column(ForeignKey("security_agents.id", ondelete="SET NULL"), nullable=True)
    agent_external_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    agent_name: Mapped[str | None] = mapped_column(String(253), nullable=True)
    rule_id: Mapped[str] = mapped_column(String(80), nullable=False)
    rule_level: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    severity: Mapped[str] = mapped_column(String(16), nullable=False, default="unknown")
    description: Mapped[str] = mapped_column(Text, nullable=False)
    source_ip: Mapped[str | None] = mapped_column(INET, nullable=True)
    target_ip: Mapped[str | None] = mapped_column(INET, nullable=True)
    event_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    raw_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    raw_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    source_generation: Mapped[str] = mapped_column(String(160), nullable=False)
    source_offset_start: Mapped[int] = mapped_column(BigInteger, nullable=False)
    source_offset_end: Mapped[int] = mapped_column(BigInteger, nullable=False)
    triage_status: Mapped[str] = mapped_column(String(24), nullable=False, default="open", server_default="open")
    agent = relationship("SecurityAgent", lazy="joined")


class SecurityCheckpoint(Base):
    __tablename__ = "security_source_checkpoints"
    __table_args__ = (
        CheckConstraint("byte_offset >= 0", name="ck_security_source_checkpoints_offset_nonnegative"),
        CheckConstraint("pending_line_bytes >= 0", name="ck_security_source_checkpoints_pending_bytes_nonnegative"),
        CheckConstraint(
            "source_status IN ('unconfigured', 'healthy', 'degraded', 'stale', 'gap', 'unknown')",
            name="ck_security_source_checkpoints_status_supported",
        ),
    )

    manager_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    source_generation: Mapped[str | None] = mapped_column(String(160), nullable=True)
    byte_offset: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0, server_default="0")
    observed_file_size: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    source_status: Mapped[str] = mapped_column(String(24), nullable=False, default="unknown", server_default="unknown")
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    gap_detected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    initial_history_skipped: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    discard_until_newline: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    pending_line_start: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    pending_line_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    pending_line_digest: Mapped[str | None] = mapped_column(String(64), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=utc_now
    )


class SecurityQuarantine(Base):
    __tablename__ = "security_quarantine"
    __table_args__ = (
        UniqueConstraint("manager_key", "source_generation", "offset_start", "offset_end", name="uq_security_quarantine_source_range"),
        Index("ix_security_quarantine_created", "created_at"),
        CheckConstraint("offset_start >= 0 AND offset_end >= offset_start", name="ck_security_quarantine_offsets"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    manager_key: Mapped[str] = mapped_column(String(64), nullable=False)
    source_generation: Mapped[str] = mapped_column(String(160), nullable=False)
    offset_start: Mapped[int] = mapped_column(BigInteger, nullable=False)
    offset_end: Mapped[int] = mapped_column(BigInteger, nullable=False)
    digest_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    reason: Mapped[str] = mapped_column(String(40), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class SecurityPolicy(Base):
    __tablename__ = "security_policies"
    __table_args__ = (
        UniqueConstraint("name", name="uq_security_policies_name"),
        CheckConstraint("min_rule_level BETWEEN 0 AND 15", name="ck_security_policies_min_rule_level"),
        CheckConstraint("length(name) BETWEEN 1 AND 120", name="ck_security_policies_name_length"),
        Index("ix_security_policies_enabled", "enabled"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    min_rule_level: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    auto_incident: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=utc_now
    )


class Incident(Base):
    __tablename__ = "incidents"
    __table_args__ = (
        UniqueConstraint("auto_alert_id", name="uq_incidents_auto_alert"),
        CheckConstraint("status IN ('open', 'investigating', 'resolved', 'closed')", name="ck_incidents_status_supported"),
        CheckConstraint("priority IN ('low', 'medium', 'high', 'critical', 'unknown')", name="ck_incidents_priority_supported"),
        CheckConstraint("version >= 1", name="ck_incidents_version_positive"),
        Index("ix_incidents_status_updated", "status", "updated_at"),
        Index("ix_incidents_assignee_status", "assignee_id", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    priority: Mapped[str] = mapped_column(String(16), nullable=False, default="unknown", server_default="unknown")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="open", server_default="open")
    assignee_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    creator_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    auto_alert_id: Mapped[int | None] = mapped_column(ForeignKey("security_alerts.id", ondelete="RESTRICT"), nullable=True)
    trigger_policy_id: Mapped[int | None] = mapped_column(ForeignKey("security_policies.id", ondelete="SET NULL"), nullable=True)
    resolution: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=utc_now
    )
    assignee = relationship("User", foreign_keys=[assignee_id], lazy="joined")
    creator = relationship("User", foreign_keys=[creator_id], lazy="joined")
    auto_alert = relationship("SecurityAlert", lazy="joined")
    policy = relationship("SecurityPolicy", lazy="joined")


class IncidentAlert(Base):
    __tablename__ = "incident_alerts"

    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id", ondelete="RESTRICT"), primary_key=True)
    alert_id: Mapped[int] = mapped_column(ForeignKey("security_alerts.id", ondelete="RESTRICT"), primary_key=True)
    linked_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    linked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class IncidentComment(Base):
    __tablename__ = "incident_comments"
    __table_args__ = (
        Index("ix_incident_comments_incident_created", "incident_id", "created_at"),
        CheckConstraint("length(body) BETWEEN 1 AND 4000", name="ck_incident_comments_body_length"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id", ondelete="RESTRICT"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    user = relationship("User", lazy="joined")


class IncidentHistory(Base):
    __tablename__ = "incident_history"
    __table_args__ = (Index("ix_incident_history_incident_created", "incident_id", "created_at", "id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id", ondelete="RESTRICT"), nullable=False)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    from_status: Mapped[str | None] = mapped_column(String(24), nullable=True)
    to_status: Mapped[str | None] = mapped_column(String(24), nullable=True)
    reason: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    details_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        UniqueConstraint("user_id", "incident_id", "kind", name="uq_notifications_user_incident_kind"),
        CheckConstraint("incident_id IS NOT NULL OR alert_id IS NOT NULL", name="ck_notifications_has_target"),
        Index("ix_notifications_user_created", "user_id", "created_at"),
        Index("ix_notifications_user_unread_created", "user_id", "read_at", "created_at", "id"),
        UniqueConstraint("user_id", "event_key", name="uq_notifications_user_event_key"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    incident_id: Mapped[int | None] = mapped_column(ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True)
    alert_id: Mapped[int | None] = mapped_column(ForeignKey("security_alerts.id", ondelete="SET NULL"), nullable=True)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    event_key: Mapped[str] = mapped_column(String(160), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class NotificationPreference(Base):
    __tablename__ = "notification_preferences"
    __table_args__ = (
        CheckConstraint(
            "min_severity IN ('low', 'medium', 'high', 'critical')",
            name="ck_notification_preferences_min_severity",
        ),
    )

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), primary_key=True)
    min_severity: Mapped[str] = mapped_column(String(16), nullable=False, default="low", server_default="low")
    sound_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class AttackScenario(Base):
    __tablename__ = "attack_scenarios"
    __table_args__ = (
        UniqueConstraint("code", name="uq_attack_scenarios_code"),
        CheckConstraint("length(code) BETWEEN 1 AND 80", name="ck_attack_scenarios_code_length"),
        CheckConstraint("length(title) BETWEEN 1 AND 160", name="ck_attack_scenarios_title_length"),
        CheckConstraint("length(expected_signal) BETWEEN 1 AND 240", name="ck_attack_scenarios_expected_signal_length"),
        Index("ix_attack_scenarios_enabled", "enabled"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(80), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(String(2000), nullable=False)
    expected_signal: Mapped[str] = mapped_column(String(240), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class SimulationSession(Base):
    __tablename__ = "simulation_sessions"
    __table_args__ = (
        CheckConstraint("status IN ('planned','running','completed','cancelled')", name="ck_simulation_sessions_status"),
        CheckConstraint("source_vm_id <> target_vm_id", name="ck_simulation_sessions_distinct_vms"),
        CheckConstraint("ended_at IS NULL OR started_at IS NULL OR ended_at >= started_at", name="ck_simulation_sessions_time_order"),
        CheckConstraint("status <> 'completed' OR (started_at IS NOT NULL AND ended_at IS NOT NULL)", name="ck_simulation_sessions_completed_times"),
        CheckConstraint("status <> 'running' OR (started_at IS NOT NULL AND ended_at IS NULL)", name="ck_simulation_sessions_running_times"),
        Index("ix_simulation_sessions_user_created", "user_id", "created_at", "id"),
        Index("ix_simulation_sessions_target_status", "target_vm_id", "status"),
        Index(
            "uq_simulation_sessions_running_target",
            "target_vm_id",
            unique=True,
            postgresql_where=text("status = 'running'"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scenario_id: Mapped[int] = mapped_column(ForeignKey("attack_scenarios.id", ondelete="RESTRICT"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    source_vm_id: Mapped[int] = mapped_column(ForeignKey("virtual_machines.id", ondelete="RESTRICT"), nullable=False)
    target_vm_id: Mapped[int] = mapped_column(ForeignKey("virtual_machines.id", ondelete="RESTRICT"), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="planned", server_default="planned")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    scenario = relationship("AttackScenario", lazy="joined")
    user = relationship("User", lazy="joined")
    source_vm = relationship("VirtualMachine", foreign_keys=[source_vm_id], lazy="joined")
    target_vm = relationship("VirtualMachine", foreign_keys=[target_vm_id], lazy="joined")
    alerts = relationship("SimulationAlert", back_populates="simulation", order_by="SimulationAlert.created_at")
    result = relationship("SimulationResult", back_populates="simulation", uselist=False)


class SimulationAlert(Base):
    __tablename__ = "simulation_alerts"
    __table_args__ = (
        CheckConstraint("match_method IN ('manual','confirmed_source')", name="ck_simulation_alerts_match_method"),
        CheckConstraint("length(match_reason) BETWEEN 1 AND 1000", name="ck_simulation_alerts_reason_length"),
        Index("ix_simulation_alerts_alert", "alert_id"),
    )

    session_id: Mapped[int] = mapped_column(ForeignKey("simulation_sessions.id", ondelete="RESTRICT"), primary_key=True)
    alert_id: Mapped[int] = mapped_column(ForeignKey("security_alerts.id", ondelete="RESTRICT"), primary_key=True)
    match_method: Mapped[str] = mapped_column(String(24), nullable=False)
    match_reason: Mapped[str] = mapped_column(String(1000), nullable=False)
    linked_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    simulation = relationship("SimulationSession", back_populates="alerts")
    alert = relationship("SecurityAlert", lazy="joined")


class SimulationResult(Base):
    __tablename__ = "simulation_results"
    __table_args__ = (
        CheckConstraint("detection_latency_ms IS NULL OR detection_latency_ms >= 0", name="ck_simulation_results_detection_latency"),
        CheckConstraint("notification_latency_ms IS NULL OR notification_latency_ms >= 0", name="ck_simulation_results_notification_latency"),
        CheckConstraint("evidence_source IN ('manual', 'correlated_alert', 'unknown')", name="ck_simulation_results_evidence_source"),
        CheckConstraint("notes IS NULL OR length(notes) <= 2000", name="ck_simulation_results_notes_length"),
    )

    session_id: Mapped[int] = mapped_column(ForeignKey("simulation_sessions.id", ondelete="RESTRICT"), primary_key=True)
    detected: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    detection_latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    notification_latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    evidence_source: Mapped[str] = mapped_column(String(24), nullable=False, default="unknown", server_default="unknown")
    notes: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    simulation = relationship("SimulationSession", back_populates="result")
