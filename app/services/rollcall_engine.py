from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.db.models import RollCall, RollCallDetail, Worker, Zone


def start_emergency_roll_call(db: Session):
    workers = db.query(Worker).filter(Worker.is_active == True).all()

    muster_zones = (
        db.query(Zone)
        .filter(Zone.zone_type == "muster")
        .all()
    )

    muster_zone_names = [zone.zone_name for zone in muster_zones]

    roll_call = RollCall(
        status="completed",
        total_workers=len(workers),
        accounted_workers=0,
        missing_workers=0,
        completed_at=datetime.now(timezone.utc),
    )

    db.add(roll_call)
    db.commit()
    db.refresh(roll_call)

    accounted_count = 0
    missing_count = 0

    for worker in workers:
        if worker.current_zone in muster_zone_names:
            worker_status = "accounted"
            accounted_count += 1
        else:
            worker_status = "missing"
            missing_count += 1

        detail = RollCallDetail(
            roll_call_id=roll_call.id,
            worker_id=worker.id,
            tag_id=worker.tag_id,
            worker_name=worker.full_name,
            department=worker.department,
            last_seen_zone=worker.current_zone,
            last_seen_location=worker.last_seen_location,
            last_seen_time=worker.last_seen_time,
            status=worker_status,
        )

        db.add(detail)

    roll_call.accounted_workers = accounted_count
    roll_call.missing_workers = missing_count

    db.commit()
    db.refresh(roll_call)

    details = (
        db.query(RollCallDetail)
        .filter(RollCallDetail.roll_call_id == roll_call.id)
        .all()
    )

    return {
        "id": roll_call.id,
        "status": roll_call.status,
        "total_workers": roll_call.total_workers,
        "accounted_workers": roll_call.accounted_workers,
        "missing_workers": roll_call.missing_workers,
        "started_at": roll_call.started_at,
        "completed_at": roll_call.completed_at,
        "muster_zones": muster_zone_names,
        "details": details,
    }