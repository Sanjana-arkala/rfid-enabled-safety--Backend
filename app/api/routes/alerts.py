from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dep import require_roles
from app.core.websocket import manager
from app.db.database import get_db
from app.db.models import Alert
from app.schemas.alert import AlertResponse, AlertStatusUpdate

from app.services.audit_service import create_audit_log

router = APIRouter(
    prefix="/alerts",
    tags=["Alerts"],
)


def build_alert_response(alert: Alert):
    return {
        "id": alert.id,
        "worker_id": alert.worker_id,
        "tag_id": alert.tag_id,
        "alert_type": alert.alert_type,
        "severity": alert.severity,
        "zone_code": alert.zone_code,
        "message": alert.message,
        "status": alert.status,
        "created_at": alert.created_at,
        "resolved_at": alert.resolved_at,
        "resolution_type": alert.resolution_type,
        "resolution_note": alert.resolution_note,
        "escalated_at": alert.escalated_at,
        "escalation_reason": alert.escalation_reason,
        "worker_name": alert.worker.full_name if alert.worker else None,
        "department": alert.worker.department if alert.worker else None,
    }


@router.get("/", response_model=list[AlertResponse])
def get_alerts(
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            [
                "safety_director",
                "shift_supervisor",
                "auditor",
            ]
        )
    ),
):
    alerts = db.query(Alert).order_by(Alert.created_at.desc()).all()

    return [build_alert_response(alert) for alert in alerts]


@router.get("/{alert_id}", response_model=AlertResponse)
def get_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            [
                "safety_director",
                "shift_supervisor",
                "auditor",
            ]
        )
    ),
):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()

    if not alert:
        raise HTTPException(
            status_code=404,
            detail="Alert not found",
        )

    return build_alert_response(alert)


@router.put("/{alert_id}/status", response_model=AlertResponse)
async def update_alert_status(
    alert_id: int,
    payload: AlertStatusUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            [
                "safety_director",
                "shift_supervisor",
            ]
        )
    ),
):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()

    if not alert:
        raise HTTPException(
            status_code=404,
            detail="Alert not found",
        )

    allowed_statuses = [
        "open",
        "acknowledged",
        "under_review",
        "resolved",
        "escalated",
    ]

    if payload.status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Allowed values: {allowed_statuses}",
        )

    old_status = alert.status
    alert.status = payload.status

    if payload.status == "resolved":
        alert.resolved_at = datetime.now(timezone.utc)
        alert.resolution_type = "manual"
        alert.resolution_note = (
            f"Resolved manually by {current_user.full_name}"
        )

    if payload.status == "escalated":
        alert.escalated_at = datetime.now(timezone.utc)
        alert.escalation_reason = (
            f"Escalated manually by {current_user.full_name}"
        )

    if payload.status in ["open", "acknowledged", "under_review"]:
        alert.resolved_at = None
        alert.resolution_type = None
        alert.resolution_note = None

    db.commit()
    db.refresh(alert)
    create_audit_log(
        db=db,
        user=current_user,
        action=f"alert_{payload.status}",
        module="alerts",
        entity_type="alert",
        entity_id=alert.id,
        description=f"Alert status changed from {old_status} to {alert.status}",
    )

    response_data = build_alert_response(alert)

    await manager.broadcast(
        {
            "type": "alert_status_updated",
            "event": "alert_status_updated",
            "alert": response_data,
            "alert_id": alert.id,
            "old_status": old_status,
            "new_status": alert.status,
        }
    )

    return response_data