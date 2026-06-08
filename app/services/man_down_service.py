from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.db.models import Alert, Worker


MAN_DOWN_THRESHOLD_MINUTES = 5


def check_man_down_workers(db: Session):
    cutoff_time = datetime.now(timezone.utc) - timedelta(
        minutes=MAN_DOWN_THRESHOLD_MINUTES
    )

    workers = (
        db.query(Worker)
        .filter(Worker.is_active == True)
        .filter(Worker.last_seen_time.isnot(None))
        .filter(Worker.last_seen_time < cutoff_time)
        .all()
    )

    created_alerts = []

    for worker in workers:
        existing_alert = (
            db.query(Alert)
            .filter(Alert.worker_id == worker.id)
            .filter(Alert.alert_type == "man_down")
            .filter(Alert.status.in_(["open", "acknowledged", "escalated"]))
            .first()
        )

        if existing_alert:
            continue

        alert = Alert(
            worker_id=worker.id,
            tag_id=worker.tag_id,
            alert_type="man_down",
            severity="critical",
            zone_code=worker.current_zone,
            message=(
                f"Man-down alert: {worker.full_name} has not moved "
                f"for more than {MAN_DOWN_THRESHOLD_MINUTES} minutes. "
                f"Last seen at {worker.current_zone or 'unknown zone'}."
            ),
            status="open",
        )

        worker.status = "alert"

        db.add(alert)
        created_alerts.append(alert)

    db.commit()

    for alert in created_alerts:
        db.refresh(alert)

    return created_alerts