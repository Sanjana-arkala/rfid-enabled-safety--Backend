import asyncio

from apscheduler.schedulers.background import BackgroundScheduler

from app.core.websocket import manager
from app.db.database import SessionLocal
from app.services.man_down_service import check_man_down_workers


scheduler = BackgroundScheduler()


def run_man_down_check():
    db = SessionLocal()

    try:
        created_alerts = check_man_down_workers(db)

        for alert in created_alerts:
            asyncio.run(
                manager.broadcast(
                    {
                        "type": "alert_created",
                        "event": "man_down_alert",
                        "alert": {
                            "alert_id": alert.id,
                            "alert_type": alert.alert_type,
                            "severity": alert.severity,
                            "worker_name": alert.worker.full_name,
                            "tag_id": alert.tag_id,
                            "zone_name": alert.zone_code,
                            "message": alert.message,
                        },
                    }
                )
            )

    finally:
        db.close()


def start_man_down_scheduler():
    if not scheduler.running:
        scheduler.add_job(
            run_man_down_check,
            "interval",
            minutes=1,
            id="man_down_check",
            replace_existing=True,
        )

        scheduler.start()


def stop_man_down_scheduler():
    if scheduler.running:
        scheduler.shutdown()