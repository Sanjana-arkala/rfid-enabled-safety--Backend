from datetime import datetime
from pydantic import BaseModel


class TrackingEventCreate(BaseModel):
    tag_id: str
    reader_code: str
    rssi: int | None = None


class TrackingEventResponse(BaseModel):
    message: str
    event_id: int

    worker_id: int
    worker_name: str
    tag_id: str
    department: str

    reader_id: int
    reader_code: str

    zone_code: str
    zone_name: str
    zone_type: str

    expected_zone: str | None = None
    actual_zone: str

    access_allowed: bool
    expected_zone_match: bool

    worker_status: str
    alert_created: bool
    alert_type: str | None = None
    duplicate_alert_exists: bool = False

    rssi: int | None = None
    created_at: datetime