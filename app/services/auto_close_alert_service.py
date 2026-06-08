from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.db.models import Alert, RFIDReader, Worker, Zone


ACTIVE_STATUSES = [
    "open",
    "acknowledged",
    "under_review",
    "escalated",
]


def auto_close_reader_offline_alerts(db: Session):
    resolved_alerts = []

    online_readers = (
        db.query(RFIDReader)
        .filter(RFIDReader.health_status == "online")
        .all()
    )

    for reader in online_readers:
        if not reader.zone:
            continue

        alerts = (
            db.query(Alert)
            .filter(
                Alert.alert_type == "reader_offline",
                Alert.zone_code == reader.zone.zone_code,
                Alert.status.in_(ACTIVE_STATUSES),
            )
            .all()
        )

        for alert in alerts:
            alert.status = "resolved"
            alert.resolved_at = datetime.now(timezone.utc)
            alert.resolution_type = "auto"
            alert.resolution_note = (
                f"Auto-resolved because reader {reader.reader_code} is online."
            )

            resolved_alerts.append(alert)

    db.commit()

    return resolved_alerts


def auto_close_worker_zone_alerts(
    db: Session,
    worker: Worker,
    current_zone: Zone,
):
    resolved_alerts = []

    active_alerts = (
        db.query(Alert)
        .filter(
            Alert.worker_id == worker.id,
            Alert.alert_type.in_(
                [
                    "unauthorized_zone",
                    "danger_zone_dwell",
                    "man_down",
                ]
            ),
            Alert.status.in_(ACTIVE_STATUSES),
        )
        .all()
    )

    for alert in active_alerts:
        should_resolve = False
        reason = ""

        if alert.alert_type == "unauthorized_zone":
            if worker.status != "alert":
                should_resolve = True
                reason = (
                    f"Auto-resolved because worker moved to {current_zone.zone_name}."
                )

        if alert.alert_type == "danger_zone_dwell":
            if current_zone.zone_type != "danger":
                should_resolve = True
                reason = (
                    f"Auto-resolved because worker exited danger zone."
                )

        if alert.alert_type == "man_down":
            if worker.status != "alert":
                should_resolve = True
                reason = (
                    "Auto-resolved because worker movement/status recovered."
                )

        if should_resolve:
            alert.status = "resolved"
            alert.resolved_at = datetime.now(timezone.utc)
            alert.resolution_type = "auto"
            alert.resolution_note = reason

            resolved_alerts.append(alert)

    db.commit()

    return resolved_alerts