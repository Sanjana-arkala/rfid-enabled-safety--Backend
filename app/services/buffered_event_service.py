from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.db.models import BufferedRFIDEvent


def create_buffered_event(
    db: Session,
    tag_id: str,
    reader_code: str,
    zone_code: str | None = None,
    rssi: int | None = None,
    reader_id: int | None = None,
    event_time: datetime | None = None,
):
    buffered_event = BufferedRFIDEvent(
        tag_id=tag_id,
        reader_id=reader_id,
        reader_code=reader_code,
        zone_code=zone_code,
        rssi=rssi,
        event_time=event_time or datetime.now(timezone.utc),
        sync_status="pending",
    )

    db.add(buffered_event)
    db.commit()
    db.refresh(buffered_event)

    return buffered_event


def get_pending_buffered_events(db: Session):
    return (
        db.query(BufferedRFIDEvent)
        .filter(BufferedRFIDEvent.sync_status == "pending")
        .order_by(BufferedRFIDEvent.event_time.asc())
        .all()
    )


def mark_buffered_event_synced(
    db: Session,
    buffered_event: BufferedRFIDEvent,
):
    buffered_event.sync_status = "synced"
    buffered_event.synced_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(buffered_event)

    return buffered_event