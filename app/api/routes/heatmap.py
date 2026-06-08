from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.dep import require_roles
from app.db.database import get_db
from app.db.models import TrackingEvent, Worker, Zone

router = APIRouter(
    prefix="/heatmap",
    tags=["Heatmap"],
)


@router.get("/activity")
def get_heatmap_activity(
    start_datetime: datetime | None = None,
    end_datetime: datetime | None = None,
    zone_type: str | None = None,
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
    query = (
        db.query(
            TrackingEvent.zone_code,
            func.count(TrackingEvent.id).label("event_count"),
        )
        .join(Zone, Zone.zone_code == TrackingEvent.zone_code)
        .join(Worker, Worker.id == TrackingEvent.worker_id)
    )

    if start_datetime:
        query = query.filter(TrackingEvent.created_at >= start_datetime)

    if end_datetime:
        query = query.filter(TrackingEvent.created_at <= end_datetime)

    if zone_type:
        query = query.filter(func.lower(Zone.zone_type) == zone_type.lower())

    zone_activity = (
        query
        .group_by(TrackingEvent.zone_code)
        .all()
    )

    results = []

    for item in zone_activity:
        zone = (
            db.query(Zone)
            .filter(Zone.zone_code == item.zone_code)
            .first()
        )

        count = item.event_count

        results.append(
            {
                "zone_code": item.zone_code,
                "zone_name": zone.zone_name if zone else None,
                "zone_type": zone.zone_type if zone else None,
                "event_count": count,
                "heat_level": get_heat_level(count),
            }
        )

    return {
        "filters": {
            "start_datetime": start_datetime,
            "end_datetime": end_datetime,
            "zone_type": zone_type,
        },
        "total_zones": len(results),
        "zones": results,
    }


def get_heat_level(count: int):
    if count >= 30:
        return "critical"

    if count >= 16:
        return "high"

    if count >= 6:
        return "medium"

    return "low"