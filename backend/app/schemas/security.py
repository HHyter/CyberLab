"""Validated API contracts for Wazuh observations, alerts, policies, and incidents."""

from datetime import datetime
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

AgentStatus = Literal["active", "disconnected", "pending", "never_connected", "unknown"]
AlertSeverity = Literal["low", "medium", "high", "critical", "unknown"]
AlertTriage = Literal["open", "acknowledged", "false_positive"]
IncidentStatus = Literal["open", "investigating", "resolved", "closed"]
IncidentPriority = Literal["low", "medium", "high", "critical", "unknown"]
SourceStatus = Literal["not_configured", "configured_unverified", "healthy", "degraded", "stale", "gap", "unknown"]
AlertEventCategory = Literal["security_event", "system_status", "unclassified"]


class SecuritySourceStatusRead(BaseModel):
    manager_key: str
    configuration_status: Literal["not_configured", "configured_unverified", "degraded"]
    source_status: SourceStatus
    last_observed_at: datetime | None
    last_alert_at: datetime | None
    error_code: str | None
    gap_detected: bool
    initial_history_skipped: bool
    alert_count: int
    agent_count: int


class SecurityAgentRead(BaseModel):
    id: int
    manager_key: str
    external_id: str
    name: str
    status: AgentStatus
    asset_id: int | None
    asset_name: str | None = None
    last_seen_at: datetime | None
    observed_at: datetime
    manager_version: str | None


class SecurityAgentPage(BaseModel):
    items: list[SecurityAgentRead]
    total: int
    page: int
    page_size: int


class AgentAssetMapping(BaseModel):
    model_config = ConfigDict(extra="forbid")

    asset_id: int | None = Field(default=None, ge=1)


class SecurityAlertRead(BaseModel):
    id: int
    manager_key: str
    external_id: str
    agent_id: int | None
    agent_external_id: str | None
    agent_name: str | None
    rule_id: str
    event_category: AlertEventCategory
    rule_level: int | None
    severity: AlertSeverity
    description: str
    source_ip: str | None
    target_ip: str | None
    event_at: datetime | None
    ingested_at: datetime
    triage_status: AlertTriage


class SecurityAlertPage(BaseModel):
    items: list[SecurityAlertRead]
    total: int
    page: int
    page_size: int


class AlertTriageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["acknowledged", "false_positive"]
    reason: str | None = Field(default=None, max_length=1000)


class PolicyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    min_rule_level: int = Field(ge=0, le=15)
    enabled: bool = True
    auto_incident: bool = True

    @model_validator(mode="after")
    def strip_name(self) -> Self:
        self.name = self.name.strip()
        if not self.name:
            raise ValueError("Policy name cannot be blank.")
        if self.description is not None:
            self.description = self.description.strip() or None
        return self


class PolicyUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str | None = Field(default=None, max_length=1000)
    min_rule_level: int | None = Field(default=None, ge=0, le=15)
    enabled: bool | None = None
    auto_incident: bool | None = None

    @model_validator(mode="after")
    def require_update_fields(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("At least one policy field is required.")
        for field in ("min_rule_level", "enabled", "auto_incident"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null.")
        return self


class PolicyRead(BaseModel):
    id: int
    name: str
    description: str | None
    min_rule_level: int
    enabled: bool
    auto_incident: bool
    created_by: int | None
    updated_by: int | None
    created_at: datetime
    updated_at: datetime


class PolicyPage(BaseModel):
    items: list[PolicyRead]
    total: int
    page: int
    page_size: int


class IncidentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=8000)
    priority: IncidentPriority = "unknown"
    alert_id: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def normalize(self) -> Self:
        self.title = self.title.strip()
        if not self.title:
            raise ValueError("Incident title cannot be blank.")
        if self.description is not None:
            self.description = self.description.strip() or None
        return self


class IncidentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=8000)
    priority: IncidentPriority | None = None

    @model_validator(mode="after")
    def validate_update(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("At least one incident field is required.")
        for field in ("title", "priority"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null.")
        if self.title is not None:
            self.title = self.title.strip()
            if not self.title:
                raise ValueError("Incident title cannot be blank.")
        if self.description is not None:
            self.description = self.description.strip() or None
        return self


class IncidentAssignment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assignee_id: int | None = Field(default=None, ge=1)


class IncidentAssigneeRead(BaseModel):
    id: int
    username: str
    display_name: str
    role: str


class IncidentCommentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    body: str = Field(min_length=1, max_length=4000)

    @model_validator(mode="after")
    def normalize(self) -> Self:
        self.body = self.body.strip()
        if not self.body:
            raise ValueError("Comment cannot be blank.")
        return self


class IncidentTransition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    to_status: IncidentStatus
    resolution: str | None = Field(default=None, max_length=2000)
    reason: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def normalize(self) -> Self:
        if self.resolution is not None:
            self.resolution = self.resolution.strip() or None
        if self.reason is not None:
            self.reason = self.reason.strip() or None
        return self


class IncidentHistoryRead(BaseModel):
    id: int
    actor_id: int | None
    action: str
    from_status: str | None
    to_status: str | None
    reason: str | None
    created_at: datetime


class IncidentCommentRead(BaseModel):
    id: int
    user_id: int
    username: str
    body: str
    created_at: datetime


class IncidentRead(BaseModel):
    id: int
    title: str
    description: str | None
    priority: IncidentPriority
    status: IncidentStatus
    assignee_id: int | None
    assignee_name: str | None = None
    creator_id: int | None
    auto_alert_id: int | None
    trigger_policy_id: int | None
    resolution: str | None
    resolved_at: datetime | None
    closed_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime


class IncidentDetailRead(IncidentRead):
    history: list[IncidentHistoryRead] = Field(default_factory=list)
    comments: list[IncidentCommentRead] = Field(default_factory=list)
    alert_ids: list[int] = Field(default_factory=list)


class IncidentPage(BaseModel):
    items: list[IncidentRead]
    total: int
    page: int
    page_size: int


class IncidentSummaryRead(BaseModel):
    """Minimum incident fields exposed to users with security summary access."""

    id: int
    title: str
    priority: IncidentPriority
    status: IncidentStatus
    created_at: datetime
    updated_at: datetime


class IncidentSummaryPage(BaseModel):
    items: list[IncidentSummaryRead]
    total: int
    page: int
    page_size: int
