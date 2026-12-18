"""Persistence models."""

from .identity import AuditLog, AuthSession, Permission, Role, User, role_permissions
from .inventory import Asset, Hypervisor, InventorySyncRun, VirtualMachine, VirtualMachineAsset, VMJob
from .legacy import LegacyAlert, LegacyAuditLog, LegacyImportBatch, LegacyVM

__all__ = [
    "Asset", "AuditLog", "AuthSession", "Hypervisor", "InventorySyncRun", "LegacyAlert", "LegacyAuditLog",
    "LegacyImportBatch", "LegacyVM", "Permission", "Role", "User", "VMJob", "VirtualMachine",
    "VirtualMachineAsset",
    "role_permissions",
]
