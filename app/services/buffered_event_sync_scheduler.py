import logging

from apscheduler.schedulers.background import BackgroundScheduler

from app.db.database import SessionLocal
from app.services.buffered_event_sync_service import sync_buffered_events


logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()


def run_buffered_event_sync():
    db = SessionLocal()

    try:
        result = sync_buffered_events(db)

        logger.info(
            "Buffered event sync completed | result=%s",
            result,
        )

    except Exception:
        db.rollback()

        logger.exception(
            "Buffered event sync scheduler failed"
        )

    finally:
        db.close()


def start_buffered_event_sync_scheduler():
    if not scheduler.running:
        scheduler.add_job(
            run_buffered_event_sync,
            "interval",
            seconds=30,
            id="buffered_event_sync_job",
            replace_existing=True,
        )

        scheduler.start()

        logger.info(
            "Buffered event sync scheduler started"
        )


def stop_buffered_event_sync_scheduler():
    if scheduler.running:
        scheduler.shutdown()

        logger.info(
            "Buffered event sync scheduler stopped"
        )