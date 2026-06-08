from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dep import require_roles
from app.core.websocket import manager
from app.db.database import get_db
from app.db.models import RollCall, RollCallDetail
from app.services.audit_service import create_audit_log
from app.services.rollcall_engine import start_emergency_roll_call


router = APIRouter(
    prefix="/rollcall",
    tags=["Emergency Roll Call"],
)


def build_roll_call_response(
    db: Session,
    roll_call: RollCall,
):
    details = (
        db.query(RollCallDetail)
        .filter(RollCallDetail.roll_call_id == roll_call.id)
        .order_by(RollCallDetail.status.desc())
        .all()
    )

    return {
        "id": roll_call.id,
        "status": roll_call.status,
        "total_workers": roll_call.total_workers,
        "accounted_workers": roll_call.accounted_workers,
        "missing_workers": roll_call.missing_workers,
        "started_at": roll_call.started_at,
        "completed_at": roll_call.completed_at,
        "details": [
            {
                "id": detail.id,
                "roll_call_id": detail.roll_call_id,
                "worker_id": detail.worker_id,
                "tag_id": detail.tag_id,
                "worker_name": detail.worker_name,
                "department": detail.department,
                "last_seen_zone": detail.last_seen_zone,
                "last_seen_location": detail.last_seen_location,
                "last_seen_time": detail.last_seen_time,
                "status": detail.status,
            }
            for detail in details
        ],
    }


@router.post("/start")
async def start_roll_call(
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            [
                "safety_director",
                "shift_supervisor",
            ]
        )
    ),
):
    result = start_emergency_roll_call(db)

    create_audit_log(
        db=db,
        user=current_user,
        action="roll_call_started",
        module="rollcall",
        entity_type="roll_call",
        entity_id=result["id"],
        description="Emergency roll-call started",
    )

    create_audit_log(
        db=db,
        user=current_user,
        action="roll_call_completed",
        module="rollcall",
        entity_type="roll_call",
        entity_id=result["id"],
        description="Emergency roll-call completed",
    )

    await manager.broadcast(
        {
            "event": "rollcall_completed",
            "roll_call_id": result["id"],
            "total_workers": result["total_workers"],
            "accounted_workers": result["accounted_workers"],
            "missing_workers": result["missing_workers"],
            "completed_at": str(result["completed_at"]),
        }
    )

    roll_call = (
        db.query(RollCall)
        .filter(RollCall.id == result["id"])
        .first()
    )

    return build_roll_call_response(db, roll_call)


@router.get("/")
def get_roll_calls(
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            [
                "safety_director",
                "shift_supervisor",
                "auditor",
            ]
        )
    ),
):
    roll_calls = (
        db.query(RollCall)
        .order_by(RollCall.started_at.desc())
        .all()
    )

    return [
        build_roll_call_response(db, roll_call)
        for roll_call in roll_calls
    ]


@router.get("/{roll_call_id}")
def get_roll_call_details(
    roll_call_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            [
                "safety_director",
                "shift_supervisor",
                "auditor",
            ]
        )
    ),
):
    roll_call = (
        db.query(RollCall)
        .filter(RollCall.id == roll_call_id)
        .first()
    )

    if not roll_call:
        raise HTTPException(
            status_code=404,
            detail="Roll-call not found",
        )

    return build_roll_call_response(db, roll_call)