from sqlalchemy.orm import Session

from app.db.models import Alert, Zone

ACTIVE_ALERT_STATUSES = [
    "open",
    "acknowledged",
    "under_review",
    "escalated",
]


AUTO_RESOLVABLE_ALERT_TYPES = [
    "unauthorized_zone",
    "unexpected_zone",
    "restricted_zone_entry",
    "danger_zone",
    "danger_zone_dwell",
    "man_down",
]


def auto_resolve_recovered_alerts(
    db: Session,
    worker_id: int,
    current_zone: Zone,
):
    """
    Auto-resolve active alerts when worker condition becomes safe again.

    POC rule:
    - If worker is now in a safe/muster zone, close previous active safety alerts.
    - If worker is no longer in the alert's original zone, close zone-based alerts.
    """

    active_alerts = (
        db.query(Alert)
        .filter(
            Alert.worker_id == worker_id,
            Alert.status.in_(ACTIVE_ALERT_STATUSES),
            Alert.alert_type.in_(AUTO_RESOLVABLE_ALERT_TYPES),
        )
        .all()
    )

    resolved_alerts = []

    for alert in active_alerts:
        should_resolve = False

        if current_zone.zone_type in ["safe", "muster"]:
            should_resolve = True

        elif alert.zone_code and alert.zone_code != current_zone.zone_code:
            should_resolve = True

        if should_resolve:
            alert.status = "resolved"
            resolved_alerts.append(alert)

    if resolved_alerts:
        db.flush()

    return resolved_alerts