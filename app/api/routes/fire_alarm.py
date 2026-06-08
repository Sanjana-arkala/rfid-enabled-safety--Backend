from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dep import require_roles
from app.core.websocket import manager
from app.db.database import get_db
from app.services.fire_alarm_service import trigger_fire_alarm_roll_call

router = APIRouter(
    prefix="/fire-alarm",
    tags=["Fire Alarm / PA Integration"],
)

emergency_state = {
    "active": False,
    "last_roll_call_id": None,
}


@router.post("/trigger")
async def trigger_fire_alarm(
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            [
                "safety_director",
                "shift_supervisor",
                "it_admin",
            ]
        )
    ),
):
    result = trigger_fire_alarm_roll_call(db)

    emergency_state["active"] = True
    emergency_state["last_roll_call_id"] = result["roll_call_id"]

    await manager.broadcast(
        {
            "type": "fire_alarm_triggered",
            "event": "fire_alarm_triggered",
            "message": "Fire alarm triggered. Emergency roll-call started automatically.",
            "emergency_mode": True,
            "roll_call_id": result["roll_call_id"],
            "total_workers": result["total_workers"],
            "accounted_workers": result["accounted_workers"],
            "missing_workers": result["missing_workers"],
        }
    )

    return result


@router.get("/status")
def get_fire_alarm_status(
    current_user=Depends(
        require_roles(
            [
                "safety_director",
                "shift_supervisor",
                "it_admin",
                "auditor",
            ]
        )
    ),
):
    return emergency_state


@router.post("/clear")
async def clear_fire_alarm(
    current_user=Depends(
        require_roles(
            [
                "safety_director",
                "it_admin",
            ]
        )
    ),
):
    emergency_state["active"] = False

    await manager.broadcast(
        {
            "type": "fire_alarm_cleared",
            "event": "fire_alarm_cleared",
            "message": "Fire alarm emergency mode cleared.",
            "emergency_mode": False,
        }
    )

    return {
        "message": "Fire alarm emergency mode cleared.",
        "emergency_mode": False,
    }