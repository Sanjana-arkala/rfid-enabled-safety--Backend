from apscheduler.schedulers.background import BackgroundScheduler

from app.db.database import SessionLocal
from app.services.data_retention_service import purge_old_tracking_events

scheduler = BackgroundScheduler()


def run_retention_cleanup():
    db = SessionLocal()

    try:
        result = purge_old_tracking_events(db)
        print(
            f"[Retention Cleanup] Deleted {result['deleted_records']} records older than {result['retention_days']} days."
        )
    except Exception as error:
        print(f"[Retention Cleanup] Failed: {error}")
    finally:
        db.close()


def start_retention_cleanup_scheduler():
    if not scheduler.running:
        scheduler.add_job(
            run_retention_cleanup,
            "interval",
            hours=12,
            id="tracking_retention_cleanup",
            replace_existing=True,
        )

        scheduler.start()


def stop_retention_cleanup_scheduler():
    if scheduler.running:
        scheduler.shutdown()