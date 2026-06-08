from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import db
from app.api.dep import require_roles
from app.db.database import get_db
from app.db.models import Alert, RFIDReader, Worker


router = APIRouter(
    prefix="/system-health",
    tags=["System Health"],
)


@router.get("/")
def get_system_health(
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            [
                "safety_director",
                "it_admin",
                "auditor",
            ]
        )
    ),
):
    database_status = "online"

    try:
        db.execute(text("SELECT 1"))
    except Exception:
        database_status = "offline"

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

    total_workers = db.query(Worker).count()
    active_workers = (
        db.query(Worker)
        .filter(Worker.is_active == True)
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

    system_status = "healthy"

    if database_status == "offline":
        system_status = "critical"
    elif offline_readers > 0 or critical_alerts > 0:
        system_status = "warning"

    escalated_alerts = (
    db.query(Alert)
    .filter(Alert.status == "escalated")
    .count()
    )

    man_down_alerts = (
        db.query(Alert)
        .filter(Alert.alert_type == "man_down")
        .filter(Alert.status.in_(["open", "acknowledged", "escalated"]))
        .count()
    )

    return {
        "system_status": system_status,
        "database_status": database_status,

        "websocket_status": "online",

        "schedulers": {
            "reader_health": "running",
            "retention_cleanup": "running",
            "alert_escalation": "running",
            "buffered_event_sync": "running",
            "man_down_detection": "running",
        },

        "total_readers": total_readers,
        "online_readers": online_readers,
        "offline_readers": offline_readers,

        "total_workers": total_workers,
        "active_workers": active_workers,

        "open_alerts": open_alerts,
        "critical_alerts": critical_alerts,
        "escalated_alerts": escalated_alerts,
        "man_down_alerts": man_down_alerts,

        "checked_at": datetime.now(timezone.utc),
    }