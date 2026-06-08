from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dep import require_roles
from app.db.database import get_db
from app.db.models import Worker


router = APIRouter(
    prefix="/tag-health",
    tags=["Tag Health"],
)


@router.get("/")
def get_tag_health_report(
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
    inactive_threshold = datetime.now(timezone.utc) - timedelta(hours=8)

    workers = db.query(Worker).all()

    results = []

    low_battery_count = 0
    inactive_count = 0

    for worker in workers:
        is_low_battery = (worker.tag_battery_level or 0) <= 20

        is_inactive = (
            worker.last_seen_time is None
            or worker.last_seen_time < inactive_threshold
        )

        if is_low_battery:
            low_battery_count += 1

        if is_inactive:
            inactive_count += 1

        results.append(
            {
                "worker_id": worker.id,
                "worker_name": worker.full_name,
                "employee_code": worker.employee_code,
                "tag_id": worker.tag_id,
                "department": worker.department,
                "battery_level": worker.tag_battery_level,
                "tag_health_status": worker.tag_health_status,
                "last_seen_time": worker.last_seen_time,
                "is_low_battery": is_low_battery,
                "is_inactive": is_inactive,
            }
        )

    return {
        "total_tags": len(results),
        "low_battery_tags": low_battery_count,
        "inactive_tags": inactive_count,
        "inactive_threshold_hours": 8,
        "tags": results,
    }