from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dep import require_roles
from app.db.database import get_db
from app.services.data_retention_service import (
    purge_old_tracking_events,
)


router = APIRouter(
    prefix="/data-retention",
    tags=["Data Retention"],
)


@router.delete("/purge-old-events")
def purge_tracking_history(
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            [
                "safety_director",
                "it_admin",
            ]
        )
    ),
):
    return purge_old_tracking_events(db)