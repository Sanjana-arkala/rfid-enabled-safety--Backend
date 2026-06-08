from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dep import require_roles
from app.db.database import get_db
from app.db.models import Worker, WorkerZoneAssignment, Zone
from app.schemas.worker_zone_assignment import (
    WorkerZoneAssignmentCreate,
    WorkerZoneAssignmentResponse,
    WorkerZoneAssignmentUpdate,
)


router = APIRouter(
    prefix="/worker-zone-assignments",
    tags=["Worker Zone Assignments"],
)


def build_assignment_response(assignment: WorkerZoneAssignment):
    return {
        "id": assignment.id,
        "worker_id": assignment.worker_id,
        "zone_id": assignment.zone_id,
        "shift_name": assignment.shift_name,
        "employee_code": assignment.worker.employee_code if assignment.worker else None,
        "worker_name": assignment.worker.full_name if assignment.worker else None,
        "tag_id": assignment.worker.tag_id if assignment.worker else None,
        "department": assignment.worker.department if assignment.worker else None,
        "zone_code": assignment.zone.zone_code if assignment.zone else None,
        "zone_name": assignment.zone.zone_name if assignment.zone else None,
        "zone_type": assignment.zone.zone_type if assignment.zone else None,
    }


@router.post("/", response_model=WorkerZoneAssignmentResponse, status_code=status.HTTP_201_CREATED)
def create_worker_zone_assignment(
    payload: WorkerZoneAssignmentCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(["safety_director", "it_admin"])),
):
    worker = db.query(Worker).filter(Worker.id == payload.worker_id).first()

    if not worker:
        raise HTTPException(status_code=404, detail="Worker not found")

    zone = db.query(Zone).filter(Zone.id == payload.zone_id).first()

    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")

    existing_assignment = (
        db.query(WorkerZoneAssignment)
        .filter(
            WorkerZoneAssignment.worker_id == payload.worker_id,
            WorkerZoneAssignment.shift_name == payload.shift_name,
        )
        .first()
    )

    if existing_assignment:
        raise HTTPException(
            status_code=400,
            detail="Worker already has an assignment for this shift",
        )

    assignment = WorkerZoneAssignment(
        worker_id=payload.worker_id,
        zone_id=payload.zone_id,
        shift_name=payload.shift_name,
    )

    db.add(assignment)
    db.commit()
    db.refresh(assignment)

    return build_assignment_response(assignment)


@router.get("/", response_model=list[WorkerZoneAssignmentResponse])
def get_worker_zone_assignments(
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(["safety_director", "shift_supervisor", "it_admin", "auditor"])
    ),
):
    assignments = db.query(WorkerZoneAssignment).all()

    return [build_assignment_response(assignment) for assignment in assignments]


@router.get("/{assignment_id}", response_model=WorkerZoneAssignmentResponse)
def get_worker_zone_assignment(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(["safety_director", "shift_supervisor", "it_admin", "auditor"])
    ),
):
    assignment = (
        db.query(WorkerZoneAssignment)
        .filter(WorkerZoneAssignment.id == assignment_id)
        .first()
    )

    if not assignment:
        raise HTTPException(status_code=404, detail="Worker zone assignment not found")

    return build_assignment_response(assignment)


@router.put("/{assignment_id}", response_model=WorkerZoneAssignmentResponse)
def update_worker_zone_assignment(
    assignment_id: int,
    payload: WorkerZoneAssignmentUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(["safety_director", "it_admin"])),
):
    assignment = (
        db.query(WorkerZoneAssignment)
        .filter(WorkerZoneAssignment.id == assignment_id)
        .first()
    )

    if not assignment:
        raise HTTPException(status_code=404, detail="Worker zone assignment not found")

    if payload.worker_id is not None:
        worker = db.query(Worker).filter(Worker.id == payload.worker_id).first()

        if not worker:
            raise HTTPException(status_code=404, detail="Worker not found")

    if payload.zone_id is not None:
        zone = db.query(Zone).filter(Zone.id == payload.zone_id).first()

        if not zone:
            raise HTTPException(status_code=404, detail="Zone not found")

    update_data = payload.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(assignment, key, value)

    db.commit()
    db.refresh(assignment)

    return build_assignment_response(assignment)


@router.delete("/{assignment_id}")
def delete_worker_zone_assignment(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(["safety_director", "it_admin"])),
):
    assignment = (
        db.query(WorkerZoneAssignment)
        .filter(WorkerZoneAssignment.id == assignment_id)
        .first()
    )

    if not assignment:
        raise HTTPException(status_code=404, detail="Worker zone assignment not found")

    db.delete(assignment)
    db.commit()

    return {
        "message": "Worker zone assignment deleted successfully"
    }