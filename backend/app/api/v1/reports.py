"""Bounded, role-scoped CSV exports with immutable export audit records."""

from __future__ import annotations

import csv
import io
import re
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ...database.engine import get_session
from ...models.inventory import Asset
from ...models.security import Incident, SecurityAlert
from ...repositories.auth import write_auth_audit
from ...repositories.security import security_alert_category_expression
from ...services.auth import permission_codes
from .dependencies import AuthAPIError, AuthContext, get_auth_context, request_id

router = APIRouter(tags=["reports"])
MAX_EXPORT_ROWS = 5_000
_SAFE_KIND = re.compile(r"^(assets|alerts|incidents)$")
_FORMULA_PREFIX = re.compile(r"^[\s\x00-\x1f]*[=+\-@]")
_FILTERS = {
    "assets": {"search", "asset_type"},
    "alerts": {"severity", "triage_status", "event_category", "from", "to"},
    "incidents": {"status"},
}


def _cell(value: Any) -> str:
    if value is None:
        return ""
    text = value.isoformat() if isinstance(value, datetime) else str(value)
    if _FORMULA_PREFIX.match(text):
        return "'" + text
    return text


def _csv_bytes(headers: tuple[str, ...], rows: list[tuple[Any, ...]]) -> bytes:
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\r\n")
    writer.writerow(headers)
    writer.writerows(tuple(_cell(value) for value in row) for row in rows)
    return ("\ufeff" + output.getvalue()).encode("utf-8")


def _authorize_export(context: AuthContext, kind: str) -> None:
    permissions = permission_codes(context.user)
    if "reports:export" not in permissions:
        raise AuthAPIError(403, "forbidden", "You do not have permission to export reports.")
    required = {
        "assets": "inventory:read",
        "alerts": "security:raw:read",
        "incidents": "security:summary:read",
    }[kind]
    if required not in permissions:
        raise AuthAPIError(403, "forbidden", "You do not have permission to export this report.")


@router.get("/api/v1/reports/{kind}.csv")
def export_csv(
    kind: str,
    request: Request,
    search: str | None = Query(default=None, max_length=128),
    asset_type: str | None = Query(default=None, pattern="^(server|workstation|network_device|security_appliance|other)$"),
    severity: str | None = Query(default=None, pattern="^(low|medium|high|critical|unknown)$"),
    event_category: str | None = Query(default=None, pattern="^(security_event|system_status|unclassified)$"),
    triage_status: str | None = Query(default=None, pattern="^(open|acknowledged|false_positive)$"),
    from_at: datetime | None = Query(default=None, alias="from"),
    to_at: datetime | None = Query(default=None, alias="to"),
    status: str | None = Query(default=None, pattern="^(open|investigating|resolved|closed)$"),
    context: AuthContext = Depends(get_auth_context),
    request_id_value: str = Depends(request_id),
    db: Session = Depends(get_session),
) -> Response:
    if not _SAFE_KIND.fullmatch(kind):
        raise AuthAPIError(404, "not_found", "The requested report is not available.")
    _authorize_export(context, kind)
    supplied_filters = set(request.query_params)
    unknown = supplied_filters - _FILTERS[kind]
    if unknown:
        raise AuthAPIError(422, "invalid_filter", "One or more filters are not supported for this report.")

    filters: list[Any] = []
    fields: tuple[str, ...]
    if kind == "assets":
        if search and search.strip():
            needle = f"%{search.strip()}%"
            filters.append((Asset.archived_at.is_(None)) & (Asset.name.ilike(needle) | Asset.hostname.ilike(needle)))
        else:
            filters.append(Asset.archived_at.is_(None))
        if asset_type:
            filters.append(Asset.asset_type == asset_type)
        fields = ("id", "name", "hostname", "ip_address", "asset_type", "criticality", "registration_source", "created_at")
        query = select(*[getattr(Asset, field) for field in fields]).where(*filters).order_by(Asset.id)
        count_query = select(func.count()).select_from(Asset).where(*filters)
        rows = db.execute(query.limit(MAX_EXPORT_ROWS + 1)).all()
    elif kind == "alerts":
        category_expression = security_alert_category_expression()
        if severity:
            filters.append(SecurityAlert.severity == severity)
        if event_category:
            filters.append(category_expression == event_category)
        if triage_status:
            filters.append(SecurityAlert.triage_status == triage_status)
        if (from_at is not None and (from_at.tzinfo is None or from_at.utcoffset() is None)) or (
            to_at is not None and (to_at.tzinfo is None or to_at.utcoffset() is None)
        ):
            raise AuthAPIError(422, "invalid_time_filter", "Alert time filters must include a UTC offset.")
        if from_at is not None:
            filters.append(SecurityAlert.event_at >= from_at.astimezone(UTC))
        if to_at is not None:
            filters.append(SecurityAlert.event_at <= to_at.astimezone(UTC))
        if from_at and to_at and from_at > to_at:
            raise AuthAPIError(422, "invalid_time_range", "The start time must not be later than the end time.")
        fields = (
            "id", "agent_name", "rule_id", "event_category", "rule_level", "severity", "description", "source_ip", "target_ip",
            "event_at", "ingested_at", "triage_status",
        )
        columns = [
            category_expression.label("event_category") if field == "event_category"
            else func.left(SecurityAlert.description, 4096).label("description") if field == "description"
            else getattr(SecurityAlert, field)
            for field in fields
        ]
        query = select(*columns).where(*filters).order_by(
            SecurityAlert.event_at.desc().nullslast(), SecurityAlert.id.desc()
        )
        count_query = select(func.count()).select_from(SecurityAlert).where(*filters)
        rows = db.execute(query.limit(MAX_EXPORT_ROWS + 1)).all()
    else:
        if status:
            filters.append(Incident.status == status)
        fields = ("id", "title", "priority", "status", "created_at", "updated_at")
        query = select(*[getattr(Incident, field) for field in fields]).where(*filters).order_by(
            Incident.updated_at.desc(), Incident.id.desc()
        )
        count_query = select(func.count()).select_from(Incident).where(*filters)
        rows = db.execute(query.limit(MAX_EXPORT_ROWS + 1)).all()

    if len(rows) > MAX_EXPORT_ROWS:
        raise AuthAPIError(413, "export_too_large", f"Exports are limited to {MAX_EXPORT_ROWS} records; narrow the filters.")

    # Prevent long event descriptions from making a bounded row count unbounded in memory.
    bounded_rows = [tuple(value[:4096] if isinstance(value, str) and field == "description" else value for field, value in zip(fields, row, strict=True)) for row in rows]
    count = int(db.scalar(count_query) or 0)
    filter_names = sorted(key for key in request.query_params if key in _FILTERS[kind])
    write_auth_audit(
        db,
        actor_id=context.user.id,
        action="report.export",
        entity_type="report",
        entity_id=kind,
        result="success",
        details={"filter_names": filter_names, "row_count": count},
        request_id=request_id_value,
    )
    db.commit()
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    filename = f"cyberlab-{kind}-{stamp}.csv"
    return Response(
        content=_csv_bytes(fields, bounded_rows),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"', "Cache-Control": "no-store"},
    )
