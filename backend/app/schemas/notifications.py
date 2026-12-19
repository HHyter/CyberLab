"""Validated notification API schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

SeverityPreference = Literal["low", "medium", "high", "critical"]


class NotificationRead(BaseModel):
    id: int
    kind: str
    severity: str
    message: str
    incident_id: int | None
    alert_id: int | None
    created_at: datetime
    read_at: datetime | None


class NotificationPage(BaseModel):
    items: list[NotificationRead]
    total: int
    unread_count: int
    page: int
    page_size: int


class NotificationPreferencesRead(BaseModel):
    min_severity: SeverityPreference = "low"
    sound_enabled: bool = False


class NotificationPreferencesUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    min_severity: SeverityPreference | None = None
    sound_enabled: bool | None = None

    @model_validator(mode="after")
    def require_change(self):
        if not self.model_fields_set or all(getattr(self, key) is None for key in self.model_fields_set):
            raise ValueError("At least one notification preference must be provided.")
        return self


class NotificationReadAllResult(BaseModel):
    marked_read: int = Field(ge=0)
    unread_count: int = Field(ge=0)
