"""Shared source-health calculation for security APIs and the Overview dashboard."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from sqlalchemy.orm import Session

from ..integrations.wazuh import WazuhConfigurationError, WazuhSettings
from ..repositories import security as repository

ConfigurationStatus = Literal["not_configured", "configured_unverified", "degraded"]
SourceStatus = Literal["not_configured", "configured_unverified", "healthy", "degraded", "stale", "gap", "unknown"]


@dataclass(frozen=True, slots=True)
class SecuritySourceSnapshot:
    manager_key: str
    configuration_status: ConfigurationStatus
    source_status: SourceStatus
    last_observed_at: datetime | None
    last_alert_at: datetime | None
    error_code: str | None
    gap_detected: bool
    initial_history_skipped: bool
    alert_count: int
    agent_count: int


def security_source_snapshot(session: Session) -> SecuritySourceSnapshot:
    """Return sanitized, consistent Wazuh source state without exposing configuration values."""
    try:
        settings = WazuhSettings.from_env()
        configuration_status: ConfigurationStatus = settings.status  # type: ignore[assignment]
        config_error = settings.error_code
        manager_key = settings.manager_key
    except WazuhConfigurationError:
        configuration_status = "degraded"
        config_error = "invalid_configuration"
        manager_key = "local-manager"

    alert_count, agent_count, checkpoint, last_alert_at = repository.source_counts(session, manager_key)
    if configuration_status == "not_configured":
        source_status: SourceStatus = "not_configured"
    elif configuration_status == "degraded":
        source_status = "degraded"
    elif checkpoint is None:
        source_status = "configured_unverified"
    else:
        source_status = checkpoint.source_status  # type: ignore[assignment]

    return SecuritySourceSnapshot(
        manager_key=manager_key,
        configuration_status=configuration_status,
        source_status=source_status,
        last_observed_at=checkpoint.updated_at if checkpoint else None,
        last_alert_at=last_alert_at,
        error_code=config_error or (checkpoint.error_code if checkpoint else None),
        gap_detected=checkpoint.gap_detected if checkpoint else False,
        initial_history_skipped=checkpoint.initial_history_skipped if checkpoint else False,
        alert_count=alert_count,
        agent_count=agent_count,
    )
