"""Persistence models."""

from .identity import AuditLog, AuthSession, Permission, Role, User, role_permissions
from .inventory import (
    Asset,
    AssetGroup,
    AssetTag,
    AssetTagLink,
    Hypervisor,
    InventorySyncRun,
    VirtualMachine,
    VirtualMachineAsset,
    VMJob,
)
from .legacy import LegacyAlert, LegacyAuditLog, LegacyImportBatch, LegacyVM
from .metrics import ResourceMetric
from .networks import IPAddress, Network, NetworkInterface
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
    "Asset", "AssetGroup", "AssetTag", "AssetTagLink", "AuditLog", "AuthSession", "Hypervisor", "InventorySyncRun", "LegacyAlert", "LegacyAuditLog",
    "LegacyImportBatch", "LegacyVM", "Permission", "Role", "User", "VMJob", "VirtualMachine",
    "VirtualMachineAsset", "Incident", "IncidentAlert", "IncidentComment", "IncidentHistory", "Notification",
    "NotificationPreference",
    "AttackScenario", "SimulationAlert", "SimulationResult", "SimulationSession",
    "SecurityAgent", "SecurityAlert", "SecurityCheckpoint", "SecurityPolicy", "SecurityQuarantine",
    "ResourceMetric",
    "Network", "NetworkInterface", "IPAddress",
    "role_permissions",
]
