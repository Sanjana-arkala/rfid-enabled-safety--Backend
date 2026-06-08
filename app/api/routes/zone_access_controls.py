from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dep import require_roles
from app.db.database import get_db
from app.db.models import Zone, ZoneAccessControl
from app.schemas.zone_access_control import (
    ZoneAccessControlCreate,
    ZoneAccessControlResponse,
    ZoneAccessControlUpdate,
)


router = APIRouter(
    prefix="/zone-access-controls",
    tags=["Zone Access Controls"],
)


def build_access_response(access: ZoneAccessControl):
    return {
        "id": access.id,
        "zone_id": access.zone_id,
        "allowed_department": access.allowed_department,
        "zone_code": access.zone.zone_code if access.zone else None,
        "zone_name": access.zone.zone_name if access.zone else None,
        "zone_type": access.zone.zone_type if access.zone else None,
    }


@router.post(
    "/",
    response_model=ZoneAccessControlResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_zone_access_control(
    payload: ZoneAccessControlCreate,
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
    zone = (
        db.query(Zone)
        .filter(Zone.id == payload.zone_id)
        .first()
    )

    if not zone:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zone not found",
        )

    existing_rule = (
        db.query(ZoneAccessControl)
        .filter(
            ZoneAccessControl.zone_id == payload.zone_id,
            ZoneAccessControl.allowed_department == payload.allowed_department,
        )
        .first()
    )

    if existing_rule:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Access rule already exists for this zone and department",
        )

    access = ZoneAccessControl(
        zone_id=payload.zone_id,
        allowed_department=payload.allowed_department,
    )

    db.add(access)
    db.commit()
    db.refresh(access)

    return build_access_response(access)


@router.get("/", response_model=list[ZoneAccessControlResponse])
def get_zone_access_controls(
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
    access_rules = db.query(ZoneAccessControl).all()

    return [
        build_access_response(access)
        for access in access_rules
    ]


@router.get("/{access_id}", response_model=ZoneAccessControlResponse)
def get_zone_access_control(
    access_id: int,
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
    access = (
        db.query(ZoneAccessControl)
        .filter(ZoneAccessControl.id == access_id)
        .first()
    )

    if not access:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zone access control rule not found",
        )

    return build_access_response(access)


@router.put("/{access_id}", response_model=ZoneAccessControlResponse)
def update_zone_access_control(
    access_id: int,
    payload: ZoneAccessControlUpdate,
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
    access = (
        db.query(ZoneAccessControl)
        .filter(ZoneAccessControl.id == access_id)
        .first()
    )

    if not access:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zone access control rule not found",
        )

    if payload.zone_id is not None:
        zone = (
            db.query(Zone)
            .filter(Zone.id == payload.zone_id)
            .first()
        )

        if not zone:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Zone not found",
            )

    update_data = payload.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(access, key, value)

    db.commit()
    db.refresh(access)

    return build_access_response(access)


@router.delete("/{access_id}")
def delete_zone_access_control(
    access_id: int,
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
    access = (
        db.query(ZoneAccessControl)
        .filter(ZoneAccessControl.id == access_id)
        .first()
    )

    if not access:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zone access control rule not found",
        )

    db.delete(access)
    db.commit()

    return {
        "message": "Zone access control rule deleted successfully"
    }