from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.db.models import Alert, IncidentWebhookLog


def send_incident_webhook(
    db: Session,
    alert: Alert,
):
    incident_payload = {
        "external_system": "Mock Incident Management System",
        "sent_at": datetime.now(timezone.utc).isoformat(),
        "incident": {
            "alert_id": alert.id,
            "alert_type": alert.alert_type,
            "severity": alert.severity,
            "status": alert.status,
            "zone_code": alert.zone_code,
            "message": alert.message,
            "created_at": (
                alert.created_at.isoformat()
                if alert.created_at
                else None
            ),
            "worker": {
                "worker_id": alert.worker_id,
                "tag_id": alert.tag_id,
                "worker_name": (
                    alert.worker.full_name
                    if alert.worker
                    else None
                ),
                "department": (
                    alert.worker.department
                    if alert.worker
                    else None
                ),
            },
        },
    }

    webhook_log = IncidentWebhookLog(
        alert_id=alert.id,
        external_system="Mock Incident Management System",
        payload_summary=(
            f"{alert.alert_type} alert "
            f"for worker tag {alert.tag_id}"
        ),
        delivery_status="sent",
        retry_count=0,
    )

    db.add(webhook_log)

    return incident_payload