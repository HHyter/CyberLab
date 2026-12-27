"""Validated metadata-only simulation contracts; no execution payloads exist."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from typing_extensions import Annotated

ScenarioCode = Annotated[str, StringConstraints(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", min_length=1, max_length=80)]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class ScenarioCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: ScenarioCode
    title: ShortText
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    expected_signal: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=240)]
    enabled: bool = True


class ScenarioUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: ShortText | None = None
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)] | None = None
    expected_signal: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=240)] | None = None
    enabled: bool | None = None

    @model_validator(mode="after")
    def require_update(self):
        if not self.model_fields_set or all(getattr(self, key) is None for key in self.model_fields_set):
            raise ValueError("At least one scenario field must be provided.")
        return self


class SimulationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario_id: int = Field(ge=1)
    source_vm_id: int = Field(ge=1)
    target_vm_id: int = Field(ge=1)

    @model_validator(mode="after")
    def require_distinct_targets(self):
        if self.source_vm_id == self.target_vm_id:
            raise ValueError("Source and target VMs must be different.")
        return self


class SimulationResultInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    detected: bool | None = None
    detection_latency_ms: int | None = Field(default=None, ge=0, le=86_400_000)
    notification_latency_ms: int | None = Field(default=None, ge=0, le=86_400_000)
    evidence_source: Literal["manual", "correlated_alert", "unknown"] = "unknown"
    notes: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] | None = None

    @model_validator(mode="after")
    def prevent_unverified_claims(self):
        if self.evidence_source == "unknown" and (
            self.detected is not None or self.detection_latency_ms is not None or self.notification_latency_ms is not None
        ):
            raise ValueError("Unknown evidence cannot include detection claims or latency values.")
        if self.evidence_source == "manual":
            if self.detected is None:
                raise ValueError("Manual evidence must record the observed detection outcome.")
            if not self.notes:
                raise ValueError("Manual evidence must include observation notes.")
            if self.detection_latency_ms is not None or self.notification_latency_ms is not None:
                raise ValueError("Manual evidence cannot include manually supplied latency values.")
        if self.detected is False and self.notification_latency_ms is not None:
            raise ValueError("Notification latency requires an observed detection.")
        if self.evidence_source == "correlated_alert" and self.detected is not True:
            raise ValueError("Correlated alert evidence must be confirmed as detected.")
        if self.evidence_source == "correlated_alert" and (
            self.detection_latency_ms is not None or self.notification_latency_ms is not None
        ):
            raise ValueError("Correlated evidence latency is calculated from persisted timestamps.")
        return self


class SimulationFinish(BaseModel):
    model_config = ConfigDict(extra="forbid")
    result: SimulationResultInput = Field(default_factory=SimulationResultInput)


class SimulationAlertLinkCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    alert_id: int = Field(ge=1)
    match_method: Literal["manual"] = "manual"
    match_reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class SimulationAlertConfirm(BaseModel):
    model_config = ConfigDict(extra="forbid")
    alert_id: int = Field(ge=1)


class SimulationScenarioRead(BaseModel):
    id: int
    code: str
    title: str
    description: str
    expected_signal: str
    enabled: bool


class SimulationAlertRead(BaseModel):
    alert_id: int
    rule_id: str
    severity: str
    event_at: datetime | None
    notification_at: datetime | None = None
    match_method: str
    match_reason: str
    linked_at: datetime


class SimulationAlertSuggestionRead(BaseModel):
    alert_id: int
    rule_id: str
    severity: str
    event_at: datetime
    agent_name: str | None
    match_signals: list[Literal["target_agent_asset", "source_target_asset_ips"]]
    match_reason: str


class SimulationResultRead(BaseModel):
    detected: bool | None
    detection_latency_ms: int | None
    notification_latency_ms: int | None
    evidence_source: str
    notes: str | None


class SimulationRead(BaseModel):
    id: int
    scenario_id: int
    scenario_title: str
    user_id: int
    status: Literal["planned", "running", "completed", "cancelled"]
    source_vm_id: int
    source_vm_name: str
    target_vm_id: int
    target_vm_name: str
    started_at: datetime | None
    ended_at: datetime | None
    created_at: datetime
    alerts: list[SimulationAlertRead]
    result: SimulationResultRead | None


class SimulationPage(BaseModel):
    items: list[SimulationRead]
    total: int
    page: int
    page_size: int
