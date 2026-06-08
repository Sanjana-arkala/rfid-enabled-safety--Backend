from typing import Any

from pydantic import BaseModel


class ZoneBase(BaseModel):
    zone_code: str
    zone_name: str
    zone_type: str
    description: str | None = None

    # NEW: geofence fields
    geofence_type: str | None = "rectangle"
    coordinates: Any | None = None


class ZoneCreate(ZoneBase):
    pass


class ZoneUpdate(BaseModel):
    zone_name: str | None = None
    zone_type: str | None = None
    description: str | None = None

    # NEW: allow updating geofence also
    geofence_type: str | None = None
    coordinates: Any | None = None


class ZoneGeofenceUpdate(BaseModel):
    geofence_type: str
    coordinates: Any


class ZoneResponse(ZoneBase):
    id: int

    class Config:
        from_attributes = True