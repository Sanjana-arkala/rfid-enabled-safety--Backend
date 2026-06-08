from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dep import require_roles
from app.db.database import get_db
from app.db.models import HRSyncLog, Worker

router = APIRouter(
    prefix="/hr",
    tags=["HR / Attendance Mock"],
)


@router.get("/workers")
def get_hr_workers(
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(["safety_director", "it_admin", "auditor"])
    ),
):
    workers = db.query(Worker).all()

    results = [
        {
            "employee_code": worker.employee_code,
            "full_name": worker.full_name,
            "department": worker.department,
            "shift_name": worker.shift_name,
            "tag_id": worker.tag_id,
            "status": worker.status,
        }
        for worker in workers
    ]

    return {
        "source_system": "Mock HR Management System",
        "total_workers": len(results),
        "workers": results,
    }


@router.get("/attendance")
def get_attendance_data(
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            ["safety_director", "shift_supervisor", "it_admin", "auditor"]
        )
    ),
):
    workers = db.query(Worker).all()

    attendance = []

    for worker in workers:
        attendance_status = "present"

        if worker.status == "offline":
            attendance_status = "absent"

        attendance.append(
            {
                "employee_code": worker.employee_code,
                "worker_name": worker.full_name,
                "department": worker.department,
                "shift_name": worker.shift_name,
                "attendance_status": attendance_status,
                "last_seen_location": worker.last_seen_location,
                "last_seen_time": worker.last_seen_time,
            }
        )

    return {
        "source_system": "Mock Attendance Management System",
        "total_records": len(attendance),
        "attendance": attendance,
    }


@router.post("/sync-workers")
def sync_workers_from_hr(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(["safety_director", "it_admin"])),
):
    workers = db.query(Worker).all()

    sync_log = HRSyncLog(
        sync_type="worker_sync_pull",
        source_system="Mock HR Management System",
        records_processed=len(workers),
        sync_status="success",
        message="Worker records pulled successfully from mock HR system.",
    )

    db.add(sync_log)
    db.commit()
    db.refresh(sync_log)

    return {
        "message": "Worker sync completed successfully.",
        "source_system": sync_log.source_system,
        "records_processed": sync_log.records_processed,
        "sync_status": sync_log.sync_status,
        "synced_at": sync_log.synced_at,
    }


@router.post("/push-attendance")
def push_attendance_to_hr(
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(["safety_director", "shift_supervisor", "it_admin"])
    ),
):
    workers = db.query(Worker).all()

    attendance_payload = []

    for worker in workers:
        attendance_status = "present"

        if worker.status == "offline":
            attendance_status = "absent"

        attendance_payload.append(
            {
                "employee_code": worker.employee_code,
                "worker_name": worker.full_name,
                "shift_name": worker.shift_name,
                "attendance_status": attendance_status,
                "last_seen_location": worker.last_seen_location,
                "last_seen_time": worker.last_seen_time,
            }
        )

    sync_log = HRSyncLog(
        sync_type="attendance_push",
        source_system="Mock Attendance Management System",
        records_processed=len(attendance_payload),
        sync_status="success",
        message="Attendance records pushed successfully to mock HR system.",
    )

    db.add(sync_log)
    db.commit()
    db.refresh(sync_log)

    return {
        "message": "Attendance push completed successfully.",
        "source_system": sync_log.source_system,
        "records_processed": sync_log.records_processed,
        "sync_status": sync_log.sync_status,
        "synced_at": sync_log.synced_at,
        "attendance_payload": attendance_payload,
    }


@router.get("/sync-logs")
def get_hr_sync_logs(
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(["safety_director", "it_admin", "auditor"])
    ),
):
    logs = db.query(HRSyncLog).order_by(HRSyncLog.synced_at.desc()).all()

    return logs