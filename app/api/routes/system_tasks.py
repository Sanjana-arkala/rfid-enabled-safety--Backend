from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.services.buffered_event_sync_service import (
    sync_buffered_events,
)
from app.services.data_retention_service import (
    purge_old_tracking_events,
)

router = APIRouter(
    prefix="/system-tasks",
    tags=["System Tasks"],
)


@router.post("/cleanup-retention")
def run_retention_cleanup(db: Session = Depends(get_db)):
    result = purge_old_tracking_events(db)

    return result


@router.post("/sync-buffered-events")
def run_buffered_event_sync(db: Session = Depends(get_db)):
    result = sync_buffered_events(db)

    return result