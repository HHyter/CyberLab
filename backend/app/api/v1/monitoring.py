"""Host resource readings and bounded persisted history."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ...database.engine import get_session
from ...repositories import inventory as repository
from ...schemas.inventory import (
    HostMonitoringRead,
    HostProviderRead,
    HostResourceVMRead,
    HostVMResourceTotals,
)
from ...schemas.monitoring import ResourceMetricHistoryRead, ResourceMetricRead
from ...services.monitoring import windows_host_metrics
from ...services.monitoring_history import read_host_history
from .dependencies import AuthContext, require_permission

router = APIRouter(prefix="/api/v1/monitoring", tags=["monitoring"])
_PAGE_SIZE_MAX = 100


@router.get("/host", response_model=HostMonitoringRead)
def get_host_resources(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=_PAGE_SIZE_MAX),
    _: AuthContext = Depends(require_permission("inventory:read")),
    db: Session = Depends(get_session),
) -> HostMonitoringRead:
    metrics = windows_host_metrics()
    summary = repository.dashboard_host_vm_resources(db)
    rows, total = repository.list_vms(
        db,
        offset=(page - 1) * page_size,
        limit=page_size,
        search=None,
        provider=None,
        state=None,
        stale=None,
        sort="name",
        descending=False,
    )
    return HostMonitoringRead(
        **metrics,
        inventory=HostVMResourceTotals(
            discovered_vms=int(summary["discovered_vms"] or 0),
            observed_running_vms=int(summary["observed_running"] or 0),
            fresh_running_vms=int(summary["fresh_running"] or 0),
            known_configured_vcpu=summary["known_vcpu_total"],
            vms_with_vcpu=int(summary["vms_with_vcpu"] or 0),
            vms_missing_vcpu=int(summary["discovered_vms"] or 0) - int(summary["vms_with_vcpu"] or 0),
            known_configured_ram_mb=summary["known_ram_total_mb"],
            vms_with_ram=int(summary["vms_with_ram"] or 0),
            vms_missing_ram=int(summary["discovered_vms"] or 0) - int(summary["vms_with_ram"] or 0),
            known_configured_disk_gb=summary["known_disk_total_gb"],
            vms_with_disk=int(summary["vms_with_disk"] or 0),
            vms_missing_disk=int(summary["discovered_vms"] or 0) - int(summary["vms_with_disk"] or 0),
            fresh_running_known_vcpu=summary["running_known_vcpu_total"],
            fresh_running_known_ram_mb=summary["running_known_ram_total_mb"],
        ),
        hypervisors=[
            HostProviderRead(
                provider=item.kind,
                available=item.available,
                last_checked_at=item.last_checked_at,
                last_error_code=item.last_error_code,
            )
            for item in repository.list_hypervisors(db)
        ],
        vms=[
            HostResourceVMRead(
                id=vm.id,
                name=vm.name,
                display_name=vm.display_name,
                provider=vm.hypervisor.kind,
                observed_status=vm.observed_status,  # type: ignore[arg-type]
                observed_at=vm.observed_at,
                stale=vm.stale,
                cpu_cores=vm.cpu_cores,
                ram_mb=vm.ram_mb,
                disk_gb=vm.disk_gb,
            )
            for vm in rows
        ],
        total_vms=total,
        page=page,
        page_size=page_size,
    )


@router.get("/history", response_model=ResourceMetricHistoryRead)
def get_resource_history(
    hours: int = Query(default=24, ge=1, le=720),
    _: AuthContext = Depends(require_permission("inventory:read")),
    db: Session = Depends(get_session),
) -> ResourceMetricHistoryRead:
    rows, total = read_host_history(db, hours=hours, limit=1000)
    return ResourceMetricHistoryRead(
        hours=hours,
        total=total,
        items=[
            ResourceMetricRead(
                sampled_at=item.sampled_at,
                cpu_pct=item.cpu_pct,
                ram_pct=item.ram_pct,
                disk_pct=item.disk_pct,
                disk_path=item.disk_path,
            )
            for item in rows
        ],
    )
