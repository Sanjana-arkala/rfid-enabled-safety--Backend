import asyncio

from apscheduler.schedulers.background import BackgroundScheduler

from app.core.websocket import manager
from app.db.database import SessionLocal
from app.db.models import Alert, RFIDReader

from app.services.auto_close_alert_service import auto_close_reader_offline_alerts

scheduler = BackgroundScheduler()


def check_reader_health():
    db = SessionLocal()

    try:
        readers = db.query(RFIDReader).all()

        changed_readers = []

        for reader in readers:

            # -------------------------------------------------
            # TEMPORARY POC LOGIC
            # Keep all readers online for simulator/demo
            # -------------------------------------------------
            previous_status = str(
                reader.health_status or "offline"
            ).lower()

            reader.health_status = "online"
            reader.status = "online"

            if previous_status != "online":
                changed_readers.append(reader)

            # -------------------------------------------------
            # OPTIONAL:
            # Auto-close old reader offline alerts
            # -------------------------------------------------
            offline_alerts = (
                db.query(Alert)
                .filter(
                    Alert.alert_type == "reader_offline",
                    Alert.zone_code == reader.zone.zone_code,
                    Alert.status.in_(
                        [
                            "open",
                            "acknowledged",
                            "under_review",
                            "escalated",
                        ]
                    ),
                )
                .all()
            )

            for alert in offline_alerts:
                alert.status = "resolved"

        auto_closed_alerts = auto_close_reader_offline_alerts(db)
        db.commit()

        # -------------------------------------------------
        # Broadcast reader status updates
        # -------------------------------------------------
        for reader in changed_readers:
            try:
                asyncio.run(
                    manager.broadcast(
                        {
                            "type": "reader_health_updated",
                            "event": "reader_health_updated",
                            "reader_id": reader.id,
                            "reader_code": reader.reader_code,
                            "status": reader.status,
                            "health_status": reader.health_status,
                            "message": (
                                f"Reader {reader.reader_code} "
                                f"is now online."
                            ),
                        }
                    )
                )

            except Exception:
                pass

    finally:
        db.close()


def start_reader_health_scheduler():
    if not scheduler.running:

        scheduler.add_job(
            check_reader_health,
            "interval",
            seconds=30,
            id="reader_health_check",
            replace_existing=True,
        )

        scheduler.start()

        print("Reader health scheduler started.")


def stop_reader_health_scheduler():
    if scheduler.running:
        scheduler.shutdown()

        print("Reader health scheduler stopped.")