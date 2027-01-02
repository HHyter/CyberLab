"""Pydantic request/response models for authentication."""

from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Username = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=64, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")]
DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: Username
    password: str = Field(min_length=1, max_length=1024)


class ChangePasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(min_length=1, max_length=1024)
    new_password: str = Field(min_length=12, max_length=256)


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    display_name: str
    role: str


class LoginResponse(BaseModel):
    user: UserPublic
    csrf_token: str


class AuthMeResponse(LoginResponse):
    permissions: list[str]


class ApiError(BaseModel):
    code: str
    message: str
    request_id: str


class UserCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: Username
    display_name: DisplayName
    password: str = Field(min_length=12, max_length=256)
    role_id: int = Field(gt=0)


class UserPasswordResetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    new_password: str = Field(min_length=12, max_length=256)


class UserUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: DisplayName | None = None
    role_id: int | None = Field(default=None, gt=0)
    active: bool | None = None

    @model_validator(mode="after")
    def reject_explicit_nulls(self):
        if not self.model_fields_set:
            raise ValueError("At least one update field is required.")
        if any(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError("Updated fields cannot be null.")
        return self


class UserListItem(BaseModel):
    id: int
    username: str
    display_name: str
    active: bool
    role_id: int
    role: str
    created_at: str
    updated_at: str


class UserPage(BaseModel):
    items: list[UserListItem]
    total: int
    page: int
    page_size: int


class RoleRead(BaseModel):
    id: int
    name: str
    permissions: list[str]


class RolePage(BaseModel):
    items: list[RoleRead]
    total: int


class PermissionRead(BaseModel):
    id: int
    code: str


class PermissionPage(BaseModel):
    items: list[PermissionRead]
    total: int


class RoleUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    permission_codes: list[str] = Field(max_length=100)


class AuditLogRead(BaseModel):
    id: int
    actor_id: int | None
    actor_username: str | None = None
    action: str
    entity_type: str
    entity_id: str | None
    result: str
    details_json: dict | list | None
    request_id: str | None
    created_at: str


class AuditLogPage(BaseModel):
    items: list[AuditLogRead]
    total: int
    page: int
    page_size: int


class VMCounts(BaseModel):
    total: int
    running: int
    stopped: int
    paused: int = 0
    suspended: int = 0
    transitioning: int = 0
    unknown: int = 0
    unavailable: int = 0
    stale: int = 0
    linked: int = 0
    unlinked: int = 0


class AssetCounts(BaseModel):
    total: int
    linked: int
    unlinked: int


class HostMetrics(BaseModel):
    captured_at: datetime | None = None
    cpu_percent: float | None
    logical_cpu_count: int | None = None
    memory_percent: float | None
    memory_used_gb: float | None
    memory_available_gb: float | None = None
    memory_total_gb: float | None
    storage_used_gb: float | None = None
    storage_available_gb: float | None = None
    storage_total_gb: float | None = None


class DashboardHypervisor(BaseModel):
    provider: str
    available: bool
    last_checked_at: datetime | None
    last_error_code: str | None


class DashboardJob(BaseModel):
    id: str
    vm_id: int
    vm_name: str
    provider: str
    action: str
    status: str
    state_before: str | None
    state_after: str | None
    error_code: str | None
    created_at: datetime


class DashboardAuditActivity(BaseModel):
    id: int
    actor_username: str | None
    action: str
    entity_type: str
    result: str
    created_at: datetime


class DashboardAlertDay(BaseModel):
    day: date
    total: int


class DashboardAlertCategories(BaseModel):
    security_event: int
    system_status: int
    unclassified: int


class DashboardAlerts(BaseModel):
    visible: bool = True
    open: int | None = None
    total: int | None = None
    source_status: str
    last_received_at: datetime | None
    by_category: DashboardAlertCategories | None = None
    by_severity: dict[str, int] | None = None
    by_day: list[DashboardAlertDay] = Field(default_factory=list)


class DashboardIncidents(BaseModel):
    total: int
    open: int
    investigating: int
    resolved: int
    closed: int


class DashboardSummary(BaseModel):
    source: str
    vms: VMCounts
    assets: AssetCounts
    hypervisors: list[DashboardHypervisor]
    jobs_failed: int
    jobs_uncertain: int
    recent_jobs: list[DashboardJob]
    recent_activity: list[DashboardAuditActivity] = Field(default_factory=list)
    alerts: DashboardAlerts
    alerts_open: int | None
    alerts_total: int | None
    incidents: DashboardIncidents | None = None
    resources: HostMetrics
