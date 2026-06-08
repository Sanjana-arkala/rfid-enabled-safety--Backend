from sqlalchemy.orm import Session

from app.db.models import Alert, NotificationLog, User


def create_notification_log(
    db: Session,
    alert_id: int,
    notification_type: str,
    recipient: str,
    message: str,
    delivery_status: str = "sent",
):
    log = NotificationLog(
        alert_id=alert_id,
        notification_type=notification_type,
        recipient=recipient,
        message=message,
        delivery_status=delivery_status,
    )

    db.add(log)
    db.commit()
    db.refresh(log)

    return log


def get_active_users_by_role(
    db: Session,
    role: str,
):
    return (
        db.query(User)
        .filter(
            User.role == role,
            User.is_active == True,
        )
        .all()
    )


def notify_role(
    db: Session,
    alert: Alert,
    role: str,
    notification_type: str,
    message_prefix: str,
):
    users = get_active_users_by_role(db, role)

    logs = []

    for user in users:
        message = (
            f"{message_prefix} | "
            f"Alert Type: {alert.alert_type} | "
            f"Severity: {alert.severity} | "
            f"Zone: {alert.zone_code} | "
            f"Message: {alert.message}"
        )

        log = create_notification_log(
            db=db,
            alert_id=alert.id,
            notification_type=notification_type,
            recipient=user.email,
            message=message,
            delivery_status="sent",
        )

        logs.append(log)

    return logs


def send_alert_notifications(
    db: Session,
    alert: Alert,
):
    logs = []

    # Technical alerts go to IT Admin
    if alert.alert_type == "reader_offline":
        logs.extend(
            notify_role(
                db=db,
                alert=alert,
                role="it_admin",
                notification_type="email",
                message_prefix="Technical Reader Alert",
            )
        )

        return logs

    # High/Critical safety alerts go to Shift Supervisor + Safety Director
    if alert.severity in ["high", "critical"]:
        logs.extend(
            notify_role(
                db=db,
                alert=alert,
                role="shift_supervisor",
                notification_type="email",
                message_prefix="High Priority Safety Alert",
            )
        )

        logs.extend(
            notify_role(
                db=db,
                alert=alert,
                role="safety_director",
                notification_type="email",
                message_prefix="Critical Safety Alert",
            )
        )

        return logs

    # Normal safety alerts go to Shift Supervisor
    logs.extend(
        notify_role(
            db=db,
            alert=alert,
            role="shift_supervisor",
            notification_type="email",
            message_prefix="Safety Alert",
        )
    )

    return logs


def send_escalation_notifications(
    db: Session,
    alert: Alert,
):
    return notify_role(
        db=db,
        alert=alert,
        role="safety_director",
        notification_type="email",
        message_prefix="Escalated Safety Alert",
    )