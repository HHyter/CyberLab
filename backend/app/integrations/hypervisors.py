"""Compatibility shim for the pre-M04 PostgreSQL VM records."""

from fastapi import HTTPException


def list_vms(rows: list[dict]) -> list[dict]:
    """Return stored records unchanged; current host state comes from M04 discovery."""
    return rows


def perform_vm_action(_vm: dict, _action: str) -> None:
    """Legacy routes cannot issue lifecycle commands; use the authorized M04 API."""
    raise HTTPException(status_code=501, detail="Use the M04 hypervisor lifecycle API.")
