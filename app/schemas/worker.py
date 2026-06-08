from datetime import datetime
from pydantic import BaseModel


class WorkerBase(BaseModel):
    employee_code: str
    full_name: str
    tag_id: str
    department: str
    shift_name: str
    status: str = "offline"

    current_zone: str | None = None
    last_seen_location: str | None = None

    tag_battery_level: int | None = 100
    tag_health_status: str | None = "active"


class WorkerCreate(WorkerBase):
    pass


class WorkerUpdate(BaseModel):
    full_name: str | None = None
    department: str | None = None
    shift_name: str | None = None
    status: str | None = None
    current_zone: str | None = None
    last_seen_location: str | None = None

    tag_battery_level: int | None = 100
    tag_health_status: str | None = "active"


class WorkerResponse(WorkerBase):
    id: int
    last_seen_time: datetime | None = None

    class Config:
        from_attributes = True