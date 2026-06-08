from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.db.models import RFIDReader, TrackingEvent, Worker
from app.services.buffered_event_service import (
    get_pending_buffered_events,
    mark_buffered_event_synced,
)


def sync_buffered_events(db: Session):
    pending_events = get_pending_buffered_events(db)

    synced_count = 0

    for buffered_event in pending_events:
        worker = (
            db.query(Worker)
            .filter(Worker.tag_id == buffered_event.tag_id)
            .first()
        )

        if not worker:
            continue

        reader = (
            db.query(RFIDReader)
            .filter(RFIDReader.reader_code == buffered_event.reader_code)
            .first()
        )

        if not reader:
            continue

        if reader.health_status == "offline":
            continue

        tracking_event = TrackingEvent(
            worker_id=worker.id,
            tag_id=buffered_event.tag_id,
            reader_id=reader.id,
            reader_code=reader.reader_code,
            zone_code=buffered_event.zone_code,
            rssi=buffered_event.rssi,
            created_at=buffered_event.event_time,
        )

        db.add(tracking_event)

        worker.last_seen_time = datetime.now(timezone.utc)
        worker.last_seen_location = reader.location_description

        reader.last_seen_at = datetime.now(timezone.utc)

        db.commit()

        mark_buffered_event_synced(db, buffered_event)

        synced_count += 1

    return {
        "message": "Buffered event sync completed",
        "total_pending": len(pending_events),
        "synced_count": synced_count,
    }