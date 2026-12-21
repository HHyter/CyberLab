"""Inventory synchronization and managed VM/asset use cases."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from ipaddress import IPv4Address, IPv6Address
from typing import cast

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models.identity import User
from ..models.inventory import (
    Asset,
    AssetGroup,
    AssetTag,
    Hypervisor,
    InventorySyncRun,
    VirtualMachine,
    VirtualMachineAsset,
)
from ..repositories import auth as auth_repository
from ..repositories import inventory as repository
from ..schemas.inventory import (
    AssetCreate,
    AssetFromVMCreate,
    AssetGroupCreate,
    AssetGroupUpdate,
    AssetTagCreate,
    AssetTagUpdate,
    AssetUpdate,
    VMMetadataUpdate,
)
from .hypervisors import HypervisorDiscovery

_HOST_LABEL = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$", re.IGNORECASE)


class InventoryNotFoundError(LookupError):
    pass


class InventoryConflictError(ValueError):
    pass


class InventoryValidationError(ValueError):
    pass


def _normalize_hostname(hostname: str | None) -> tuple[str | None, str | None]:
    if hostname is None:
        return None, None
    display = hostname.strip()
    if display.endswith("."):
        display = display[:-1]
    if not display or any(ord(char) < 33 for char in display):
        raise InventoryValidationError("Hostname is invalid.")
    try:
        ascii_name = display.encode("idna").decode("ascii").casefold()
    except UnicodeError as exc:
        raise InventoryValidationError("Hostname is invalid.") from exc
    labels = ascii_name.split(".")
    if len(ascii_name) > 253 or any(not _HOST_LABEL.fullmatch(label) for label in labels):
        raise InventoryValidationError("Hostname is invalid.")
    return display, ascii_name


def _ip_text(value: IPv4Address | IPv6Address | str | None) -> str | None:
    return str(value) if value is not None else None


def _validate_owner(session: Session, owner_id: int | None) -> None:
    if owner_id is not None and auth_repository.user_by_id(session, owner_id) is None:
        raise InventoryNotFoundError("The selected owner was not found.")


def _audit(
    session: Session,
    actor: User | None,
    action: str,
    entity_type: str,
    entity_id: str | None,
    request_id: str | None,
    result: str,
    details: dict[str, object],
) -> None:
    auth_repository.write_auth_audit(
        session,
        actor_id=actor.id if actor else None,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        result=result,
        details=details,
        request_id=request_id,
    )


def _asset_group(session: Session, group_id: int | None) -> AssetGroup | None:
    if group_id is None:
        return None
    group = repository.asset_group_by_id(session, group_id, lock=True)
    if group is None:
        raise InventoryNotFoundError("The selected asset group was not found.")
    return group


def _asset_tags(session: Session, tag_ids: list[int]) -> list[AssetTag]:
    if any(tag_id <= 0 for tag_id in tag_ids) or len(set(tag_ids)) != len(tag_ids):
        raise InventoryValidationError("Tag IDs must be unique positive integers.")
    tags = repository.asset_tags_by_ids(session, tag_ids, lock=True)
    if len(tags) != len(tag_ids):
        raise InventoryNotFoundError("One or more selected asset tags were not found.")
    return tags


def create_asset_group(session: Session, actor: User, payload: AssetGroupCreate, request_id: str) -> AssetGroup:
    group = AssetGroup(name=payload.name, description=payload.description)
    session.add(group)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        _audit(session, actor, "assets.group.create", "asset_group", None, request_id, "failure", {"reason": "duplicate_name"})
        session.commit()
        raise InventoryConflictError("An asset group with that name already exists.") from exc
    _audit(session, actor, "assets.group.create", "asset_group", str(group.id), request_id, "success", {"changed_fields": ["name", "description"]})
    session.commit()
    return group


def update_asset_group(
    session: Session, actor: User, group_id: int, payload: AssetGroupUpdate, request_id: str
) -> AssetGroup:
    group = repository.asset_group_by_id(session, group_id, lock=True)
    if group is None:
        raise InventoryNotFoundError("Asset group was not found.")
    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(group, field, value)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        _audit(session, actor, "assets.group.update", "asset_group", str(group_id), request_id, "failure", {"reason": "duplicate_name"})
        session.commit()
        raise InventoryConflictError("An asset group with that name already exists.") from exc
    _audit(session, actor, "assets.group.update", "asset_group", str(group.id), request_id, "success", {"changed_fields": sorted(changes)})
    session.commit()
    return group


def delete_asset_group(session: Session, actor: User, group_id: int, request_id: str) -> None:
    group = repository.asset_group_by_id(session, group_id, lock=True)
    if group is None:
        raise InventoryNotFoundError("Asset group was not found.")
    if repository.asset_group_asset_count(session, group_id):
        raise InventoryConflictError("The asset group is still assigned to one or more assets.")
    session.delete(group)
    _audit(session, actor, "assets.group.delete", "asset_group", str(group_id), request_id, "success", {})
    session.commit()


def create_asset_tag(session: Session, actor: User, payload: AssetTagCreate, request_id: str) -> AssetTag:
    tag = AssetTag(name=payload.name)
    session.add(tag)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        _audit(session, actor, "assets.tag.create", "asset_tag", None, request_id, "failure", {"reason": "duplicate_name"})
        session.commit()
        raise InventoryConflictError("An asset tag with that name already exists.") from exc
    _audit(session, actor, "assets.tag.create", "asset_tag", str(tag.id), request_id, "success", {"changed_fields": ["name"]})
    session.commit()
    return tag


def update_asset_tag(session: Session, actor: User, tag_id: int, payload: AssetTagUpdate, request_id: str) -> AssetTag:
    tag = repository.asset_tag_by_id(session, tag_id, lock=True)
    if tag is None:
        raise InventoryNotFoundError("Asset tag was not found.")
    tag.name = payload.name
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        _audit(session, actor, "assets.tag.update", "asset_tag", str(tag_id), request_id, "failure", {"reason": "duplicate_name"})
        session.commit()
        raise InventoryConflictError("An asset tag with that name already exists.") from exc
    _audit(session, actor, "assets.tag.update", "asset_tag", str(tag.id), request_id, "success", {"changed_fields": ["name"]})
    session.commit()
    return tag


def delete_asset_tag(session: Session, actor: User, tag_id: int, request_id: str) -> None:
    tag = repository.asset_tag_by_id(session, tag_id, lock=True)
    if tag is None:
        raise InventoryNotFoundError("Asset tag was not found.")
    if repository.asset_tag_use_count(session, tag_id):
        raise InventoryConflictError("The asset tag is still assigned to one or more assets.")
    session.delete(tag)
    _audit(session, actor, "assets.tag.delete", "asset_tag", str(tag_id), request_id, "success", {})
    session.commit()


def synchronize_inventory(
    session: Session,
    discovery: HypervisorDiscovery,
    actor: User | None,
    request_id: str,
) -> list[dict[str, object]]:
    """Persist only observed provider records; incomplete scans never mark data absent."""
    repository.lock_inventory_sync(session)
    results: list[dict[str, object]] = []
    infos = {item.provider: item for item in discovery.providers}
    for snapshot in discovery.snapshots:
        kind = snapshot.provider.value
        info = infos.get(snapshot.provider)
        hypervisor = repository.hypervisor_by_kind(session, kind, lock=True)
        if hypervisor is None and (snapshot.available or snapshot.observations):
            hypervisor = Hypervisor(name=f"{snapshot.provider.value.title()} host", kind=kind)
            session.add(hypervisor)
            session.flush()

        if hypervisor is not None:
            hypervisor.available = snapshot.available
            hypervisor.version = info.version if info else None
            hypervisor.capabilities_json = sorted(item.value for item in info.capabilities) if info else []
            hypervisor.last_checked_at = snapshot.observed_at
            hypervisor.last_error_code = snapshot.error_code or (info.reason if info and not info.available else None)

        run_status = "succeeded" if snapshot.complete else ("partial" if snapshot.available else "failed")
        run = InventorySyncRun(
            provider=kind,
            status=run_status,
            complete=snapshot.complete,
            observed_count=len(snapshot.observations),
            error_code=snapshot.error_code or (info.reason if info and not info.available else None),
            actor_id=actor.id if actor else None,
            request_id=request_id,
            started_at=datetime.now(UTC),
            finished_at=datetime.now(UTC),
        )
        repository.sync_run(session, run)

        if hypervisor is None:
            results.append(
                {
                    "provider": kind,
                    "available": snapshot.available,
                    "complete": snapshot.complete,
                    "observed_count": len(snapshot.observations),
                    "status": run_status,
                    "error_code": run.error_code,
                }
            )
            continue

        seen: set[str] = set()
        vm_capabilities = sorted(item.value for item in info.capabilities) if info else []
        for observation in snapshot.observations:
            if observation.identity.provider is not snapshot.provider:
                continue
            identifier = observation.identity.external_id
            seen.add(identifier)
            vm = repository.vm_by_identity(session, hypervisor.id, identifier, lock=True)
            if vm is None:
                vm = VirtualMachine(hypervisor_id=hypervisor.id, identifier=identifier, name=observation.name)
                session.add(vm)
            vm.name = observation.name
            vm.observed_status = observation.state.value
            vm.raw_state = observation.raw_state[:120]
            vm.capabilities_json = vm_capabilities
            vm.observed_at = observation.observed_at
            vm.last_seen_at = observation.observed_at
            vm.stale = False
            # Human-managed metadata (display_name, ownership, criticality,
            # resources, archive state) deliberately survives provider refresh.

        if snapshot.complete:
            for vm in repository.stale_vms_for_provider(session, hypervisor.id, sorted(seen)):
                vm.stale = True

        results.append(
            {
                "provider": kind,
                "available": snapshot.available,
                "complete": snapshot.complete,
                "observed_count": len(snapshot.observations),
                "status": run_status,
                "error_code": run.error_code,
            }
        )

    _audit(
        session,
        actor,
        "inventory.sync",
        "inventory",
        None,
        request_id,
        "success" if all(result["status"] == "succeeded" for result in results) else "partial",
        {"providers": len(results), "observed_count": sum(cast(int, item["observed_count"]) for item in results)},
    )
    session.commit()
    return results


def update_vm_metadata(
    session: Session, actor: User, vm_id: int, payload: VMMetadataUpdate, request_id: str
) -> VirtualMachine:
    vm = repository.vm_by_id(session, vm_id, lock=True)
    if vm is None:
        raise InventoryNotFoundError("Virtual machine was not found.")
    changes = payload.model_dump(exclude_unset=True)
    if "owner_id" in changes:
        _validate_owner(session, changes["owner_id"])
    for field, value in changes.items():
        setattr(vm, field, value)
    _audit(session, actor, "inventory.vm.metadata.update", "virtual_machine", str(vm.id), request_id, "success", {"changed_fields": sorted(changes)})
    session.commit()
    session.refresh(vm)
    return vm


def unregister_vm(session: Session, actor: User, vm_id: int, request_id: str) -> None:
    """Archive a VM record in CyberLab without issuing a hypervisor command."""
    vm = repository.vm_by_id(session, vm_id, lock=True)
    if vm is None:
        raise InventoryNotFoundError("Virtual machine was not found.")
    active_job = repository.existing_active_job(session, vm_id, lock=True)
    if active_job is not None:
        _audit(
            session,
            actor,
            "inventory.vm.unregister",
            "virtual_machine",
            str(vm.id),
            request_id,
            "failure",
            {"reason": "active_lifecycle_job"},
        )
        session.commit()
        raise InventoryConflictError("A queued, running, or uncertain lifecycle job must be reconciled first.")
    vm.archived_at = datetime.now(UTC)
    _audit(
        session,
        actor,
        "inventory.vm.unregister",
        "virtual_machine",
        str(vm.id),
        request_id,
        "success",
        {"changed_fields": ["archived_at"], "provider_unchanged": True},
    )
    session.commit()


def create_asset(session: Session, actor: User, payload: AssetCreate, request_id: str) -> Asset:
    _validate_owner(session, payload.owner_id)
    group = _asset_group(session, payload.group_id)
    tags = _asset_tags(session, payload.tag_ids)
    hostname, normalized = _normalize_hostname(payload.hostname)
    asset = Asset(
        name=payload.name,
        hostname=hostname,
        hostname_normalized=normalized,
        ip_address=_ip_text(payload.ip_address),
        registration_source="manual",
        asset_type=payload.asset_type,
        criticality=payload.criticality,
        description=payload.description,
        group=group,
        tags=tags,
        owner_id=payload.owner_id,
    )
    session.add(asset)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        _audit(session, actor, "assets.create", "asset", None, request_id, "failure", {"reason": "duplicate_identity"})
        session.commit()
        raise InventoryConflictError("An asset with that hostname or IP address already exists.") from exc
    _audit(session, actor, "assets.create", "asset", str(asset.id), request_id, "success", {"changed_fields": ["name", "hostname", "ip_address", "asset_type"]})
    session.commit()
    return asset


def create_asset_from_vm(
    session: Session, actor: User, vm_id: int, payload: AssetFromVMCreate, request_id: str
) -> Asset:
    """Create and link one asset in a single transaction under a locked VM row."""
    vm = repository.vm_by_id(session, vm_id, lock=True)
    if vm is None:
        raise InventoryNotFoundError("Virtual machine was not found.")
    if repository.vm_asset_link(session, vm_id) is not None:
        raise InventoryConflictError("The virtual machine already has a linked asset.")
    _validate_owner(session, payload.owner_id)
    group = _asset_group(session, payload.group_id)
    tags = _asset_tags(session, payload.tag_ids)
    hostname, normalized = _normalize_hostname(payload.hostname)
    asset = Asset(
        name=payload.name or vm.display_name or vm.name,
        hostname=hostname,
        hostname_normalized=normalized,
        ip_address=_ip_text(payload.ip_address),
        registration_source="virtual_machine",
        asset_type=payload.asset_type,
        criticality=payload.criticality,
        description=payload.description,
        group=group,
        tags=tags,
        owner_id=payload.owner_id,
    )
    session.add(asset)
    try:
        session.flush()
        link = VirtualMachineAsset(vm_id=vm.id, asset_id=asset.id, linked_by=actor.id)
        session.add(link)
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        _audit(
            session,
            actor,
            "inventory.vm_asset.create.failure",
            "virtual_machine",
            str(vm_id),
            request_id,
            "failure",
            {"reason": "identity_or_link_conflict"},
        )
        session.commit()
        raise InventoryConflictError("The asset identity or VM association conflicts with another record.") from exc

    _audit(
        session,
        actor,
        "assets.create_from_vm",
        "asset",
        str(asset.id),
        request_id,
        "success",
        {"vm_id": vm.id, "changed_fields": ["name", "hostname", "ip_address", "asset_type"]},
    )
    _audit(
        session,
        actor,
        "inventory.vm_asset.link",
        "virtual_machine",
        str(vm.id),
        request_id,
        "success",
        {"asset_id": asset.id, "source": "virtual_machine_registration"},
    )
    asset_id = asset.id
    session.commit()
    result = repository.asset_by_id(session, asset_id)
    if result is None:
        raise InventoryNotFoundError("The newly created asset could not be reloaded.")
    return result


def update_asset(session: Session, actor: User, asset_id: int, payload: AssetUpdate, request_id: str) -> Asset:
    asset = repository.asset_by_id(session, asset_id, lock=True)
    if asset is None:
        raise InventoryNotFoundError("Asset was not found.")
    changes = payload.model_dump(exclude_unset=True)
    if "owner_id" in changes:
        _validate_owner(session, changes["owner_id"])
    if "group_id" in changes:
        asset.group = _asset_group(session, changes["group_id"])
    if "tag_ids" in changes:
        asset.tags = _asset_tags(session, changes["tag_ids"])
    next_hostname = changes.get("hostname", asset.hostname)
    next_ip = changes.get("ip_address", asset.ip_address)
    if next_hostname is None and next_ip is None and asset.registration_source == "manual":
        raise InventoryValidationError("An asset must include a hostname or IP address.")
    if "hostname" in changes:
        display, normalized = _normalize_hostname(changes["hostname"])
        asset.hostname = display
        asset.hostname_normalized = normalized
    if "ip_address" in changes:
        asset.ip_address = _ip_text(changes["ip_address"])
    for field, value in changes.items():
        if field in {"group_id", "tag_ids"}:
            continue
        if field not in {"hostname", "ip_address"} and value is not None:
            setattr(asset, field, value)
        elif field in {"description", "owner_id"}:
            setattr(asset, field, value)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        _audit(session, actor, "assets.update", "asset", str(asset_id), request_id, "failure", {"reason": "duplicate_identity"})
        session.commit()
        raise InventoryConflictError("An asset with that hostname or IP address already exists.") from exc
    _audit(session, actor, "assets.update", "asset", str(asset.id), request_id, "success", {"changed_fields": sorted(changes)})
    session.commit()
    return asset


def archive_asset(session: Session, actor: User, asset_id: int, request_id: str) -> None:
    asset = repository.asset_by_id(session, asset_id, lock=True)
    if asset is None:
        raise InventoryNotFoundError("Asset was not found.")
    asset.archived_at = datetime.now(UTC)
    _audit(session, actor, "assets.archive", "asset", str(asset.id), request_id, "success", {"changed_fields": ["archived_at"]})
    session.commit()


def link_vm_asset(session: Session, actor: User, vm_id: int, asset_id: int, request_id: str) -> VirtualMachineAsset:
    vm = repository.vm_by_id(session, vm_id, lock=True)
    asset = repository.asset_by_id(session, asset_id, lock=True)
    if vm is None or asset is None:
        raise InventoryNotFoundError("Virtual machine or asset was not found.")
    # Lock both parent rows (runtime may not UPDATE the link table); this
    # serializes competing links while preserving the link table's least grant.
    existing_vm = repository.vm_asset_link(session, vm_id)
    existing_asset = repository.asset_link_for_asset(session, asset_id)
    if existing_vm or existing_asset:
        if existing_vm and existing_vm.asset_id == asset_id:
            return existing_vm
        raise InventoryConflictError("A virtual machine and an asset can each have only one active link.")
    link = VirtualMachineAsset(vm_id=vm.id, asset_id=asset.id, linked_by=actor.id)
    session.add(link)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise InventoryConflictError("The virtual machine or asset is already linked.") from exc
    _audit(session, actor, "inventory.vm_asset.link", "virtual_machine", str(vm.id), request_id, "success", {"asset_id": asset.id})
    session.commit()
    return link


def unlink_vm_asset(session: Session, actor: User, vm_id: int, request_id: str) -> None:
    vm = repository.vm_by_id(session, vm_id, lock=True)
    if vm is None:
        raise InventoryNotFoundError("Virtual machine was not found.")
    link = repository.vm_asset_link(session, vm_id)
    if link is None:
        raise InventoryNotFoundError("The virtual machine has no linked asset.")
    asset_id = link.asset_id
    session.delete(link)
    _audit(session, actor, "inventory.vm_asset.unlink", "virtual_machine", str(vm_id), request_id, "success", {"asset_id": asset_id})
    session.commit()
    session.expire(vm, ["asset_link"])
