from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.db.models import TrackingEvent


RETENTION_DAYS = 90


def purge_old_tracking_events(db: Session):
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=RETENTION_DAYS)

    old_events = (
        db.query(TrackingEvent)
        .filter(TrackingEvent.created_at < cutoff_date)
    )

    deleted_count = old_events.count()

    old_events.delete(synchronize_session=False)

    db.commit()

    return {
        "message": "Old tracking events purged successfully",
        "retention_days": RETENTION_DAYS,
        "deleted_records": deleted_count,
        "cutoff_date": cutoff_date.isoformat(),
    }