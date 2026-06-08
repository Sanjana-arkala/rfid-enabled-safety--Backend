from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.db.models import RollCall, RollCallDetail, Worker, Zone


def trigger_fire_alarm_roll_call(db: Session):
    workers = db.query(Worker).all()

    muster_zones = (
        db.query(Zone)
        .filter(Zone.zone_type == "muster")
        .all()
    )

    muster_zone_names = {
        zone.zone_name for zone in muster_zones
    }

    total_workers = len(workers)
    accounted_workers = 0
    missing_workers = 0

    roll_call = RollCall(
        status="completed",
        total_workers=total_workers,
        accounted_workers=0,
        missing_workers=0,
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
    )

    db.add(roll_call)
    db.flush()

    for worker in workers:
        is_accounted = worker.current_zone in muster_zone_names

        detail_status = "accounted" if is_accounted else "missing"

        if is_accounted:
            accounted_workers += 1
        else:
            missing_workers += 1

        detail = RollCallDetail(
            roll_call_id=roll_call.id,
            worker_id=worker.id,
            tag_id=worker.tag_id,
            worker_name=worker.full_name,
            department=worker.department,
            last_seen_zone=worker.current_zone,
            last_seen_location=worker.last_seen_location,
            last_seen_time=worker.last_seen_time,
            status=detail_status,
        )

        db.add(detail)

    roll_call.accounted_workers = accounted_workers
    roll_call.missing_workers = missing_workers

    db.commit()
    db.refresh(roll_call)

    return {
        "message": "Fire alarm triggered. Emergency roll-call completed.",
        "emergency_mode": True,
        "roll_call_id": roll_call.id,
        "total_workers": total_workers,
        "accounted_workers": accounted_workers,
        "missing_workers": missing_workers,
        "started_at": roll_call.started_at,
        "completed_at": roll_call.completed_at,
    }