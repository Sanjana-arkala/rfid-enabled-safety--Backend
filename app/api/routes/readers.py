from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dep import require_roles
from app.db.database import get_db
from app.db.models import RFIDReader, Zone
from app.schemas.reader import (
    RFIDReaderCreate,
    RFIDReaderResponse,
    RFIDReaderUpdate,
)
from app.services.reader_monitor import check_reader_health

router = APIRouter(
    prefix="/readers",
    tags=["RFID Readers"],
)


def build_reader_response(reader: RFIDReader):
    return {
        "id": reader.id,
        "reader_code": reader.reader_code,
        "reader_name": reader.reader_name,
        "zone_id": reader.zone_id,
        "location_description": reader.location_description,
        "health_status": reader.health_status,
        "last_seen_at": reader.last_seen_at,
        "zone_code": reader.zone.zone_code if reader.zone else None,
        "zone_name": reader.zone.zone_name if reader.zone else None,
        "zone_type": reader.zone.zone_type if reader.zone else None,
    }


@router.post(
    "/",
    response_model=RFIDReaderResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_reader(
    payload: RFIDReaderCreate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(["safety_director", "it_admin"])
    ),
):
    zone = db.query(Zone).filter(Zone.id == payload.zone_id).first()

    if not zone:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zone not found",
        )

    existing_reader = (
        db.query(RFIDReader)
        .filter(RFIDReader.reader_code == payload.reader_code)
        .first()
    )

    if existing_reader:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reader code already exists",
        )

    reader = RFIDReader(**payload.model_dump())

    db.add(reader)
    db.commit()
    db.refresh(reader)

    return build_reader_response(reader)


@router.get("/", response_model=list[RFIDReaderResponse])
def get_readers(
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
    readers = (
    db.query(RFIDReader)
    .order_by(RFIDReader.reader_code.asc())
    .all()
)
    return [build_reader_response(reader) for reader in readers]

@router.get("/health/status")
def get_reader_health_status(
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
    offline_threshold_minutes = 2

    readers = db.query(RFIDReader).all()

    results = []

    now = datetime.now(timezone.utc)

    for reader in readers:
        if reader.last_seen_at:
            time_difference = now - reader.last_seen_at

            if time_difference > timedelta(minutes=offline_threshold_minutes):
                reader.health_status = "offline"
            else:
                reader.health_status = "online"

        else:
            reader.health_status = "offline"

        results.append(
            {
                "reader_id": reader.id,
                "reader_code": reader.reader_code,
                "reader_name": reader.reader_name,
                "zone_name": reader.zone.zone_name if reader.zone else None,
                "health_status": reader.health_status,
                "last_seen_at": reader.last_seen_at,
            }
        )

    db.commit()

    return {
        "total_readers": len(results),
        "offline_threshold_minutes": offline_threshold_minutes,
        "readers": results,
    }
@router.get("/{reader_id}", response_model=RFIDReaderResponse)
def get_reader(
    reader_id: int,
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
    reader = (
        db.query(RFIDReader)
        .filter(RFIDReader.id == reader_id)
        .first()
    )

    if not reader:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reader not found",
        )

    return build_reader_response(reader)


@router.put("/{reader_id}", response_model=RFIDReaderResponse)
def update_reader(
    reader_id: int,
    payload: RFIDReaderUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(["safety_director", "it_admin"])
    ),
):
    reader = (
        db.query(RFIDReader)
        .filter(RFIDReader.id == reader_id)
        .first()
    )

    if not reader:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reader not found",
        )

    if payload.zone_id is not None:
        zone = db.query(Zone).filter(Zone.id == payload.zone_id).first()

        if not zone:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Zone not found",
            )

    update_data = payload.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(reader, key, value)

    db.commit()
    db.refresh(reader)

    return build_reader_response(reader)


@router.delete("/{reader_id}")
def delete_reader(
    reader_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(["safety_director", "it_admin"])
    ),
):
    reader = (
        db.query(RFIDReader)
        .filter(RFIDReader.id == reader_id)
        .first()
    )

    if not reader:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reader not found",
        )

    db.delete(reader)
    db.commit()

    return {
        "message": "RFID reader deleted successfully"
    }

@router.post("/health-check")
def run_reader_health_check(
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            [
                "safety_director",
                "it_admin",
            ]
        )
    ),
):
    return check_reader_health(db)        