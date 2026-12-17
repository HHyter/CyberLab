from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...database.engine import get_session
from ...schemas.requests import ActionRequest
from ...services.legacy import run_vm_action
from ...services.legacy import vms as list_vms
from ..v1.dependencies import AuthContext, require_csrf, require_permission

router = APIRouter(prefix="/api/vms")


@router.get("", dependencies=[Depends(require_permission("inventory:read"))])
def get_vms(db: Session = Depends(get_session)):
    return {"source": "PostgreSQL", "items": list_vms(db)}


@router.post(
    "/{vm_id}/actions",
    dependencies=[Depends(require_csrf), Depends(require_permission("vm:operate"))],
)
def vm_action(
    vm_id: str,
    request: ActionRequest,
    context: AuthContext = Depends(require_permission("vm:operate")),
    db: Session = Depends(get_session),
):
    return run_vm_action(db, context.user, vm_id, request.action)
