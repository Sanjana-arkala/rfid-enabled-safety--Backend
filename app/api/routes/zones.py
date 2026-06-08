from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dep import require_roles
from app.db.database import get_db

from app.db.models import (
    Zone,
    ZoneAccessControl,
)    
from app.schemas import zone
from app.schemas.zone import (
    ZoneCreate,
    ZoneGeofenceUpdate,
    ZoneResponse,
    ZoneUpdate,
)

router = APIRouter(
    prefix="/zones",
    tags=["Zones"],
)


@router.post(
    "/",
    response_model=ZoneResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_zone(
    payload: ZoneCreate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(["safety_director", "it_admin"])
    ),
):
    existing_zone = (
        db.query(Zone)
        .filter(Zone.zone_code == payload.zone_code)
        .first()
    )

    if existing_zone:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Zone code already exists",
        )

    zone = Zone(**payload.model_dump())

    db.add(zone)
    db.commit()
    db.refresh(zone)

    return zone


@router.get("/")
def get_zones(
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
    zones = (
        db.query(Zone)
        .order_by(Zone.zone_code.asc())
        .all()
    )

    result = []

    for zone in zones:
        access_controls = (
            db.query(ZoneAccessControl)
            .filter(ZoneAccessControl.zone_id == zone.id)
            .all()
        )

        result.append(
            {
                "id": zone.id,
                "zone_code": zone.zone_code,
                "zone_name": zone.zone_name,
                "zone_type": zone.zone_type,
                "description": zone.description,
                "geofence_type": zone.geofence_type,
                "coordinates": zone.coordinates,
                "allowed_departments": [
                    access.allowed_department
                    for access in access_controls
                ],
            }
        )

    return result




@router.put("/{zone_id}", response_model=ZoneResponse)
def update_zone(
    zone_id: int,
    payload: ZoneUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(["safety_director", "it_admin"])
    ),
):
    zone = (
        db.query(Zone)
        .filter(Zone.id == zone_id)
        .first()
    )

    if not zone:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zone not found",
        )

    update_data = payload.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(zone, key, value)

    db.commit()
    db.refresh(zone)

    return zone

@router.put(
    "/{zone_id}/geofence",
    response_model=ZoneResponse,
)
def update_zone_geofence(
    zone_id: int,
    payload: ZoneGeofenceUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(["safety_director", "it_admin"])
    ),
):
    zone = (
        db.query(Zone)
        .filter(Zone.id == zone_id)
        .first()
    )

    if not zone:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zone not found",
        )

    allowed_types = [
        "polygon",
        "circle",
        "rectangle",
    ]

    if payload.geofence_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid geofence type",
        )

    zone.geofence_type = payload.geofence_type
    zone.coordinates = payload.coordinates

    db.commit()
    db.refresh(zone)

    return zone

@router.delete("/{zone_id}/geofence")
def delete_zone_geofence(
    zone_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(["safety_director", "it_admin"])
    ),
):
    zone = db.query(Zone).filter(Zone.id == zone_id).first()

    if not zone:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zone not found",
        )

    zone.geofence_type = "rectangle"
    zone.coordinates = None

    db.commit()
    db.refresh(zone)

    return {"message": "Geofence deleted successfully"}


@router.delete("/{zone_id}")
def delete_zone(
    zone_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(["safety_director", "it_admin"])
    ),
):
    zone = (
        db.query(Zone)
        .filter(Zone.id == zone_id)
        .first()
    )

    if not zone:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zone not found",
        )

    db.delete(zone)
    db.commit()

    return {
        "message": "Zone deleted successfully"
    }