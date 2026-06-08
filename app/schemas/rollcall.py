from datetime import datetime
from pydantic import BaseModel


class RollCallDetailResponse(BaseModel):
    id: int
    worker_id: int
    tag_id: str
    worker_name: str
    department: str
    last_seen_zone: str | None = None
    last_seen_location: str | None = None
    last_seen_time: datetime | None = None
    status: str

    class Config:
        from_attributes = True


class RollCallResponse(BaseModel):
    id: int
    status: str
    total_workers: int
    accounted_workers: int
    missing_workers: int
    started_at: datetime
    completed_at: datetime | None = None
    details: list[RollCallDetailResponse]