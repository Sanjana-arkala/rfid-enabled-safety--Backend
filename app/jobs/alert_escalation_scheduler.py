import logging
from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.background import BackgroundScheduler

from app.core.config import settings
from app.core.websocket import manager
from app.db.database import SessionLocal
from app.db.models import Alert
from app.services.notification_service import send_escalation_notifications
from app.services.incident_webhook_service import send_incident_webhook

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()


def escalate_pending_alerts():
    db = SessionLocal()

    try:
        cutoff_time = datetime.now(timezone.utc) - timedelta(
            minutes=settings.ALERT_ESCALATION_MINUTES
        )

        alerts = (
            db.query(Alert)
            .filter(
                Alert.status == "open",
                Alert.severity.in_(["high", "critical"]),
                Alert.created_at <= cutoff_time,
            )
            .all()
        )

        escalated_count = 0

        for alert in alerts:
            alert.status = "escalated"
            alert.escalated_at = datetime.now(timezone.utc)
            alert.escalation_reason = (
                f"Alert not acknowledged within "
                f"{settings.ALERT_ESCALATION_MINUTES} minutes"
            )

            db.add(alert)
            db.flush()
            db.refresh(alert)

            send_escalation_notifications(db, alert)
            send_incident_webhook(db, alert)

            escalated_count += 1

            logger.warning(
                "Alert escalated automatically | alert_id=%s | type=%s | severity=%s",
                alert.id,
                alert.alert_type,
                alert.severity,
            )

        db.commit()

        if escalated_count > 0:
            manager.broadcast_sync(
                {
                    "type": "alerts_escalated",
                    "event": "alerts_escalated",
                    "count": escalated_count,
                    "message": (
                        f"{escalated_count} alert(s) "
                        f"escalated automatically"
                    ),
                }
            )

            logger.warning(
                "%s alert(s) escalated automatically",
                escalated_count,
            )

    except Exception:
        db.rollback()

        logger.exception("Alert escalation job failed")

    finally:
        db.close()


def start_alert_escalation_scheduler():
    if not scheduler.running:
        scheduler.add_job(
            escalate_pending_alerts,
            "interval",
            minutes=1,
            id="alert_escalation_job",
            replace_existing=True,
        )

        scheduler.start()

        logger.info("Alert escalation scheduler started")


def stop_alert_escalation_scheduler():
    if scheduler.running:
        scheduler.shutdown()

        logger.info("Alert escalation scheduler stopped")