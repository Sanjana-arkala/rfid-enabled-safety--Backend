from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dep import require_roles
from app.db.database import get_db
from app.db.models import Worker
from app.schemas.worker import WorkerCreate, WorkerResponse, WorkerUpdate


router = APIRouter(
    prefix="/workers",
    tags=["Workers"],
)


@router.post(
    "/",
    response_model=WorkerResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_worker(
    payload: WorkerCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(["safety_director", "it_admin"])),
):
    existing_employee = (
        db.query(Worker)
        .filter(Worker.employee_code == payload.employee_code)
        .first()
    )

    if existing_employee:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Employee code already exists",
        )

    existing_tag = (
        db.query(Worker)
        .filter(Worker.tag_id == payload.tag_id)
        .first()
    )

    if existing_tag:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tag ID already exists",
        )

    worker = Worker(**payload.model_dump())

    db.add(worker)
    db.commit()
    db.refresh(worker)

    return worker


@router.get("/", response_model=list[WorkerResponse])
def get_workers(
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            [
                "safety_director",
                "shift_supervisor",
                "it_admin",
                "auditor",
            ]
        )
    ),
):
    workers = db.query(Worker).all()
    return workers


@router.get("/{worker_id}", response_model=WorkerResponse)
def get_worker(
    worker_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            [
                "safety_director",
                "shift_supervisor",
                "it_admin",
                "auditor",
            ]
        )
    ),
):
    worker = (
        db.query(Worker)
        .filter(Worker.id == worker_id)
        .first()
    )

    if not worker:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Worker not found",
        )

    return worker


@router.put("/{worker_id}", response_model=WorkerResponse)
def update_worker(
    worker_id: int,
    payload: WorkerUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(["safety_director", "it_admin"])),
):
    worker = (
        db.query(Worker)
        .filter(Worker.id == worker_id)
        .first()
    )

    if not worker:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Worker not found",
        )

    update_data = payload.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(worker, key, value)

    db.commit()
    db.refresh(worker)

    return worker


@router.delete("/{worker_id}")
def delete_worker(
    worker_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(["safety_director", "it_admin"])),
):
    worker = (
        db.query(Worker)
        .filter(Worker.id == worker_id)
        .first()
    )

    if not worker:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Worker not found",
        )

    db.delete(worker)
    db.commit()

    return {
        "message": "Worker deleted successfully"
    }