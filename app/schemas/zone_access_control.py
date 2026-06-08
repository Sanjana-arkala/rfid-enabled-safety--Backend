from pydantic import BaseModel


class ZoneAccessControlBase(BaseModel):
    zone_id: int
    allowed_department: str


class ZoneAccessControlCreate(ZoneAccessControlBase):
    pass


class ZoneAccessControlUpdate(BaseModel):
    zone_id: int | None = None
    allowed_department: str | None = None


class ZoneAccessControlResponse(ZoneAccessControlBase):
    id: int
    zone_code: str | None = None
    zone_name: str | None = None
    zone_type: str | None = None

    class Config:
        from_attributes = True