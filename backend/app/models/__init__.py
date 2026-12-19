"""Persistence models."""

from .identity import AuditLog, AuthSession, Permission, Role, User, role_permissions
from .inventory import Asset, Hypervisor, InventorySyncRun, VirtualMachine, VirtualMachineAsset, VMJob
from .legacy import LegacyAlert, LegacyAuditLog, LegacyImportBatch, LegacyVM
from .security import (
    AttackScenario,
    Incident,
    IncidentAlert,
    IncidentComment,
    IncidentHistory,
    Notification,
    NotificationPreference,
    SecurityAgent,
    SecurityAlert,
    SecurityCheckpoint,
    SecurityPolicy,
    SecurityQuarantine,
    SimulationAlert,
    SimulationResult,
    SimulationSession,
)

__all__ = [
    "Asset", "AuditLog", "AuthSession", "Hypervisor", "InventorySyncRun", "LegacyAlert", "LegacyAuditLog",
    "LegacyImportBatch", "LegacyVM", "Permission", "Role", "User", "VMJob", "VirtualMachine",
    "VirtualMachineAsset", "Incident", "IncidentAlert", "IncidentComment", "IncidentHistory", "Notification",
    "NotificationPreference",
    "AttackScenario", "SimulationAlert", "SimulationResult", "SimulationSession",
    "SecurityAgent", "SecurityAlert", "SecurityCheckpoint", "SecurityPolicy", "SecurityQuarantine",
    "role_permissions",
]
