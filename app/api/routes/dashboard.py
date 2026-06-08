from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dep import require_roles
from app.db.database import get_db
from app.db.models import Alert, RFIDReader, RollCall, Worker


router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"],
)


@router.get("/summary")
def get_dashboard_summary(
    db: Session = Depends(get_db),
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
    total_workers = db.query(Worker).count()

    safe_workers = (
        db.query(Worker)
        .filter(Worker.status == "safe")
        .count()
    )

    warning_workers = (
        db.query(Worker)
        .filter(Worker.status == "warning")
        .count()
    )

    alert_workers = (
        db.query(Worker)
        .filter(Worker.status == "alert")
        .count()
    )

    offline_workers = (
        db.query(Worker)
        .filter(Worker.status == "offline")
        .count()
    )

    open_alerts = (
        db.query(Alert)
        .filter(Alert.status == "open")
        .count()
    )

    critical_alerts = (
        db.query(Alert)
        .filter(Alert.severity == "critical")
        .count()
    )

    total_readers = db.query(RFIDReader).count()

    online_readers = (
        db.query(RFIDReader)
        .filter(RFIDReader.health_status == "online")
        .count()
    )

    offline_readers = (
        db.query(RFIDReader)
        .filter(RFIDReader.health_status == "offline")
        .count()
    )

    latest_roll_call = (
        db.query(RollCall)
        .order_by(RollCall.started_at.desc())
        .first()
    )

    return {
        "total_workers": total_workers,
        "safe_workers": safe_workers,
        "warning_workers": warning_workers,
        "alert_workers": alert_workers,
        "offline_workers": offline_workers,
        "open_alerts": open_alerts,
        "critical_alerts": critical_alerts,
        "total_readers": total_readers,
        "online_readers": online_readers,
        "offline_readers": offline_readers,
        "latest_roll_call": {
            "id": latest_roll_call.id,
            "status": latest_roll_call.status,
            "total_workers": latest_roll_call.total_workers,
            "accounted_workers": latest_roll_call.accounted_workers,
            "missing_workers": latest_roll_call.missing_workers,
            "started_at": latest_roll_call.started_at,
            "completed_at": latest_roll_call.completed_at,
        }
        if latest_roll_call
        else None,
    }