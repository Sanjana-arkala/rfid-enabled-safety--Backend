from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dep import require_roles
from app.db.database import get_db
from app.db.models import Worker, Zone


router = APIRouter(
    prefix="/zone-occupancy",
    tags=["Zone Occupancy"],
)


@router.get("/")
def get_zone_occupancy(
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
    zones = db.query(Zone).all()

    results = []

    for zone in zones:
        workers = (
            db.query(Worker)
            .filter(Worker.current_zone == zone.zone_name)
            .all()
        )

        results.append(
            {
                "zone_id": zone.id,
                "zone_code": zone.zone_code,
                "zone_name": zone.zone_name,
                "zone_type": zone.zone_type,
                "worker_count": len(workers),
                "workers": [
                    {
                        "worker_id": worker.id,
                        "full_name": worker.full_name,
                        "tag_id": worker.tag_id,
                        "department": worker.department,
                        "status": worker.status,
                    }
                    for worker in workers
                ],
            }
        )

    return {
        "total_zones": len(results),
        "zones": results,
    }