from datetime import datetime

from pydantic import BaseModel


class RFIDReaderBase(BaseModel):
    reader_code: str
    reader_name: str
    zone_id: int
    location_description: str | None = None


class RFIDReaderCreate(RFIDReaderBase):
    pass


class RFIDReaderUpdate(BaseModel):
    reader_name: str | None = None
    zone_id: int | None = None
    location_description: str | None = None


class RFIDReaderResponse(RFIDReaderBase):
    id: int
    
    health_status: str | None = None
    last_seen_at: datetime | None = None

    zone_code: str | None = None
    zone_name: str | None = None
    zone_type: str | None = None

    class Config:
        from_attributes = True