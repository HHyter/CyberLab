from fastapi import APIRouter, HTTPException

from ...core.config import MODE
from ...core.database import record_audit
from ...integrations.hypervisors import list_vms, perform_vm_action
from ...schemas.requests import ActionRequest

router = APIRouter(prefix="/api/vms")


@router.get("")
def get_vms():
    return {"mode": MODE, "items": list_vms()}


@router.post("/{vm_id}/actions")
def vm_action(vm_id: str, request: ActionRequest):
    vm = next((item for item in list_vms() if item["id"] == vm_id), None)
    if not vm:
        raise HTTPException(status_code=404, detail="Không tìm thấy VM trong inventory")
    state = vm["state"].casefold()
    if request.action == "start" and state in {"running", "poweron"}:
        raise HTTPException(status_code=409, detail="Máy ảo đang chạy")
    if request.action == "shutdown" and state not in {"running", "poweron"}:
        raise HTTPException(status_code=409, detail="Máy ảo không ở trạng thái chạy")
    perform_vm_action(vm, request.action)
    detail = f"{vm['hypervisor']} / {vm['id']} / mode={MODE}"
    record_audit("operator", f"vm.{request.action}", vm["name"], detail)
    return {"ok": True, "vm_id": vm_id, "action": request.action}
