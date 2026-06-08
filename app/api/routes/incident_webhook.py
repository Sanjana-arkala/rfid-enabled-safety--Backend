from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dep import require_roles
from app.db.database import get_db
from app.db.models import Alert, IncidentWebhookLog
from app.services.incident_webhook_service import send_incident_webhook


router = APIRouter(
    prefix="/incident-webhook",
    tags=["Incident Webhook"],
)


@router.post("/send/{alert_id}")
def send_webhook_for_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            [
                "safety_director",
                "shift_supervisor",
                "it_admin",
            ]
        )
    ),
):
    alert = (
        db.query(Alert)
        .filter(Alert.id == alert_id)
        .first()
    )

    if not alert:
        raise HTTPException(
            status_code=404,
            detail="Alert not found",
        )

    payload = send_incident_webhook(
        db=db,
        alert=alert,
    )

    db.commit()

    return {
        "message": "Incident webhook sent successfully.",
        "payload": payload,
    }


@router.get("/logs")
def get_incident_webhook_logs(
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            [
                "safety_director",
                "shift_supervisor",
                "it_admin",
                "auditor",
            ]
        )
    ),
):
    logs = (
        db.query(IncidentWebhookLog)
        .order_by(IncidentWebhookLog.sent_at.desc())
        .all()
    )

    return logs


@router.post("/resend/{log_id}")
def resend_incident_webhook(
    log_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            [
                "safety_director",
                "it_admin",
            ]
        )
    ),
):
    webhook_log = (
        db.query(IncidentWebhookLog)
        .filter(IncidentWebhookLog.id == log_id)
        .first()
    )

    if not webhook_log:
        raise HTTPException(
            status_code=404,
            detail="Webhook log not found",
        )

    alert = (
        db.query(Alert)
        .filter(Alert.id == webhook_log.alert_id)
        .first()
    )

    if not alert:
        raise HTTPException(
            status_code=404,
            detail="Associated alert not found",
        )

    payload = send_incident_webhook(
        db=db,
        alert=alert,
    )

    webhook_log.retry_count += 1
    webhook_log.delivery_status = "resent"
    webhook_log.sent_at = datetime.now(timezone.utc)

    db.commit()

    return {
        "message": "Incident webhook resent successfully.",
        "payload": payload,
    }