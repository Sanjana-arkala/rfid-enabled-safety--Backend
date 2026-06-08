from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.db.models import Alert, RFIDReader


READER_OFFLINE_THRESHOLD_MINUTES = 2


def check_reader_health(db: Session):
    now = datetime.now(timezone.utc)

    readers = db.query(RFIDReader).all()

    offline_readers = []

    for reader in readers:
        if reader.last_seen_at is None:
            reader.health_status = "offline"
            offline_readers.append(reader)
            create_reader_offline_alert(db, reader)
            continue

        offline_limit = now - timedelta(minutes=READER_OFFLINE_THRESHOLD_MINUTES)

        if reader.last_seen_at < offline_limit:
            reader.health_status = "offline"
            offline_readers.append(reader)
            create_reader_offline_alert(db, reader)
        else:
            reader.health_status = "online"

    db.commit()

    return {
        "total_readers": len(readers),
        "offline_readers": len(offline_readers),
        "offline_reader_codes": [
            reader.reader_code for reader in offline_readers
        ],
    }


def create_reader_offline_alert(db: Session, reader: RFIDReader):
    existing_alert = (
        db.query(Alert)
        .filter(
            Alert.alert_type == "reader_offline",
            Alert.zone_code == reader.zone.zone_code if reader.zone else None,
            Alert.status.in_(
                [
                    "open",
                    "acknowledged",
                    "under_review",
                    "escalated",
                ]
            ),
        )
        .first()
    )

    if existing_alert:
        return

    alert = Alert(
        worker_id=1,
        tag_id="SYSTEM",
        alert_type="reader_offline",
        severity="high",
        zone_code=reader.zone.zone_code if reader.zone else None,
        message=f"RFID reader {reader.reader_code} is offline",
        status="open",
    )

    db.add(alert)