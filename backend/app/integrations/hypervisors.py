"""VirtualBox and VMware command-line adapters."""

import os
import shutil
import subprocess
from pathlib import Path

from fastapi import HTTPException

from ..core.config import MODE
from ..core.database import db_session, utc_now


def hypervisor_executable(name: str) -> str | None:
    """Prefer a configured executable path, then fall back to PATH lookup."""
    variable = "CYBERLAB_VBOXMANAGE" if name == "VBoxManage" else "CYBERLAB_VMRUN"
    configured = os.getenv(variable, "").strip().strip('"')
    if configured and Path(configured).is_file():
        return configured
    return shutil.which(name)


def list_vms() -> list[dict]:
    with db_session() as db:
        rows = [dict(row) for row in db.execute("SELECT * FROM vms ORDER BY hypervisor,name")]
    if MODE != "live":
        return rows

    vbox = hypervisor_executable("VBoxManage")
    vmrun = hypervisor_executable("vmrun")
    running_vmware: set[str] = set()
    if vmrun:
        try:
            result = subprocess.run([vmrun, "-T", "ws", "list"], capture_output=True, text=True, timeout=8, check=False)
            if result.returncode == 0:
                running_vmware = {line.strip().casefold() for line in result.stdout.splitlines()[1:] if line.strip()}
        except (OSError, subprocess.TimeoutExpired):
            pass

    for vm in rows:
        try:
            if vm["hypervisor"].casefold() == "virtualbox" and vbox and vm["ref"]:
                result = subprocess.run(
                    [vbox, "showvminfo", vm["ref"], "--machinereadable"],
                    capture_output=True, text=True, timeout=8, check=False,
                )
                if result.returncode == 0:
                    state_line = next((line for line in result.stdout.splitlines() if line.startswith("VMState=")), "")
                    vm["state"] = state_line.split("=", 1)[-1].strip('"') if state_line else "unknown"
            elif vm["hypervisor"].casefold() == "vmware" and vm["ref"]:
                vm["state"] = "running" if vm["ref"].casefold() in running_vmware else "poweredOff"
        except (OSError, subprocess.TimeoutExpired):
            vm["state"] = "unavailable"
    return rows


def perform_vm_action(vm: dict, action: str) -> None:
    if MODE != "live":
        with db_session() as db:
            new_state = "running" if action == "start" else "poweredOff"
            db.execute("UPDATE vms SET state=?,updated_at=? WHERE id=?", (new_state, utc_now(), vm["id"]))
        return

    hypervisor = vm["hypervisor"].casefold()
    if hypervisor == "virtualbox":
        executable = hypervisor_executable("VBoxManage")
        if not executable or not vm["ref"]:
            raise HTTPException(status_code=409, detail="Thiếu VBoxManage hoặc UUID VM trong inventory")
        command = (
            [executable, "startvm", vm["ref"], "--type", "headless"]
            if action == "start"
            else [executable, "controlvm", vm["ref"], "acpipowerbutton"]
        )
    elif hypervisor == "vmware":
        executable = hypervisor_executable("vmrun")
        if not executable or not vm["ref"]:
            raise HTTPException(status_code=409, detail="Thiếu vmrun hoặc đường dẫn VMX trong inventory")
        command = (
            [executable, "-T", "ws", "start", vm["ref"], "nogui"]
            if action == "start"
            else [executable, "-T", "ws", "stop", vm["ref"], "soft"]
        )
    else:
        raise HTTPException(status_code=409, detail=f"Hypervisor chưa hỗ trợ: {vm['hypervisor']}")

    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=30, check=False)
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(status_code=504, detail="Hypervisor không phản hồi trong 30 giây") from exc
    except OSError as exc:
        raise HTTPException(status_code=503, detail=f"Không chạy được hypervisor CLI: {exc}") from exc
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "Lệnh hypervisor thất bại").strip()[-500:]
        raise HTTPException(status_code=502, detail=detail)
    with db_session() as db:
        state = "running" if action == "start" else "poweringDown"
        db.execute("UPDATE vms SET state=?,updated_at=? WHERE id=?", (state, utc_now(), vm["id"]))
