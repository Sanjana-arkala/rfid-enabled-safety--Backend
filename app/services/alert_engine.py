from datetime import timedelta

from sqlalchemy.orm import Session

from app.db.models import Alert, TrackingEvent, Worker, Zone, ZoneAccessControl, WorkerZoneAssignment
from app.services.notification_service import send_alert_notifications
from app.services.incident_webhook_service import send_incident_webhook


ACTIVE_ALERT_STATUSES = [
    "open",
    "acknowledged",
    "under_review",
    "escalated",
]


def evaluate_tracking_event_alerts(
    db: Session,
    worker: Worker,
    zone: Zone,
    tracking_event: TrackingEvent,
):
    alert_created = False
    alert_type = None
    worker_status = "safe"
    expected_zone_name = None
    expected_zone_match = True

    assignment = (
        db.query(WorkerZoneAssignment)
        .filter(
            WorkerZoneAssignment.worker_id == worker.id,
            WorkerZoneAssignment.shift_name == worker.shift_name,
        )
        .first()
    )

    if assignment and assignment.zone:
        expected_zone_name = assignment.zone.zone_name
        if assignment.zone_id != zone.id:
            expected_zone_match = False

    access_allowed = is_access_allowed(db, worker, zone)

    if not access_allowed:
        alert_created = True
        alert_type = "unauthorized_zone"
        worker_status = "alert"

    elif not expected_zone_match:
        alert_created = True
        alert_type = "unexpected_zone"
        worker_status = "warning"

    elif zone.zone_type == "restricted":
        alert_created = True
        alert_type = "restricted_zone_entry"
        worker_status = "alert"

    elif zone.zone_type == "danger":
        dwell_exceeded = check_danger_zone_dwell_time(
            db=db,
            worker_id=worker.id,
            current_zone_code=zone.zone_code,
            current_event_time=tracking_event.created_at,
        )

        if dwell_exceeded:
            alert_created = True
            alert_type = "danger_zone_dwell"
            worker_status = "alert"
        else:
            alert_created = True
            alert_type = "danger_zone"
            worker_status = "warning"

    man_down_detected = check_man_down_condition(
        db=db,
        worker_id=worker.id,
        current_zone_code=zone.zone_code,
        current_event_time=tracking_event.created_at,
    )

    if man_down_detected:
        alert_created = True
        alert_type = "man_down"
        worker_status = "alert"

    duplicate_alert_exists = False

    if alert_created and alert_type:
        duplicate_alert_exists = has_open_duplicate_alert(
            db=db,
            worker_id=worker.id,
            alert_type=alert_type,
            zone_code=zone.zone_code,
        )

        if not duplicate_alert_exists:
            alert = Alert(
                worker_id=worker.id,
                tag_id=worker.tag_id,
                alert_type=alert_type,
                severity=get_alert_severity(alert_type),
                zone_code=zone.zone_code,
                message=build_alert_message(
                    worker_name=worker.full_name,
                    zone_name=zone.zone_name,
                    alert_type=alert_type,
                    expected_zone_name=expected_zone_name,
                ),
                status="open",
            )

            db.add(alert)
            db.flush()
            db.refresh(alert)

            send_alert_notifications(db, alert)
            send_incident_webhook(db, alert)

    return {
        "alert_created": alert_created,
        "alert_type": alert_type,
        "worker_status": worker_status,
        "expected_zone_name": expected_zone_name,
        "expected_zone_match": expected_zone_match,
        "access_allowed": access_allowed,
        "duplicate_alert_exists": duplicate_alert_exists,
    }


def is_access_allowed(db: Session, worker: Worker, zone: Zone):
    department_rule = (
        db.query(ZoneAccessControl)
        .filter(
            ZoneAccessControl.zone_id == zone.id,
            ZoneAccessControl.allowed_department == worker.department,
        )
        .first()
    )

    all_rule = (
        db.query(ZoneAccessControl)
        .filter(
            ZoneAccessControl.zone_id == zone.id,
            ZoneAccessControl.allowed_department == "All",
        )
        .first()
    )

    return department_rule is not None or all_rule is not None


def has_open_duplicate_alert(db: Session, worker_id: int, alert_type: str, zone_code: str):
    existing_alert = (
        db.query(Alert)
        .filter(
            Alert.worker_id == worker_id,
            Alert.alert_type == alert_type,
            Alert.zone_code == zone_code,
            Alert.status.in_(ACTIVE_ALERT_STATUSES),
        )
        .first()
    )

    return existing_alert is not None


def check_danger_zone_dwell_time(
    db: Session,
    worker_id: int,
    current_zone_code: str,
    current_event_time,
):
    dwell_limit_minutes = 10

    latest_events = (
        db.query(TrackingEvent)
        .filter(TrackingEvent.worker_id == worker_id)
        .order_by(TrackingEvent.created_at.desc())
        .all()
    )

    zone_start_time = current_event_time

    for event in latest_events:
        if event.zone_code == current_zone_code:
            zone_start_time = event.created_at
        else:
            break

    dwell_duration = current_event_time - zone_start_time

    return dwell_duration >= timedelta(minutes=dwell_limit_minutes)


def check_man_down_condition(
    db: Session,
    worker_id: int,
    current_zone_code: str,
    current_event_time,
):
    man_down_limit_minutes = 5

    latest_events = (
        db.query(TrackingEvent)
        .filter(TrackingEvent.worker_id == worker_id)
        .order_by(TrackingEvent.created_at.desc())
        .all()
    )

    stationary_start_time = current_event_time

    for event in latest_events:
        if event.zone_code == current_zone_code:
            stationary_start_time = event.created_at
        else:
            break

    stationary_duration = current_event_time - stationary_start_time

    return stationary_duration >= timedelta(minutes=man_down_limit_minutes)


def build_alert_message(
    worker_name: str,
    zone_name: str,
    alert_type: str,
    expected_zone_name: str | None = None,
):
    if alert_type == "unauthorized_zone":
        return f"{worker_name} entered unauthorized zone: {zone_name}"

    if alert_type == "unexpected_zone":
        return f"{worker_name} is in {zone_name}, but expected zone is {expected_zone_name}"

    if alert_type == "restricted_zone_entry":
        return f"{worker_name} entered restricted zone: {zone_name}"

    if alert_type == "danger_zone_dwell":
        return f"{worker_name} stayed more than 10 minutes in danger zone: {zone_name}"

    if alert_type == "danger_zone":
        return f"{worker_name} entered danger zone: {zone_name}"

    if alert_type == "man_down":
        return f"Possible man-down detected for {worker_name} in zone: {zone_name}"

    return f"{worker_name} triggered safety alert in zone: {zone_name}"


def get_alert_severity(alert_type: str):
    if alert_type == "man_down":
        return "critical"

    if alert_type in ["unauthorized_zone", "restricted_zone_entry", "danger_zone_dwell"]:
        return "high"

    if alert_type in ["danger_zone", "unexpected_zone"]:
        return "medium"

    return "low"