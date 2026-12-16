from typing import Literal

from pydantic import BaseModel, Field

from ..core.database import utc_now


class AlertIngest(BaseModel):
    event_id: str = Field(min_length=1, max_length=180)
    agent: str = Field(default="Wazuh", max_length=180)
    rule_id: str = Field(default="unknown", max_length=80)
    level: int = Field(ge=0, le=15)
    description: str = Field(min_length=1, max_length=2000)
    source_ip: str = Field(default="", max_length=64)
    timestamp: str = Field(default_factory=utc_now, max_length=80)


class ActionRequest(BaseModel):
    action: Literal["start", "shutdown"]
