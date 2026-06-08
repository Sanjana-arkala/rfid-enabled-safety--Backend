from datetime import datetime
from pydantic import BaseModel


class AlertResponse(BaseModel):
    id: int
    worker_id: int
    tag_id: str

    alert_type: str
    severity: str
    zone_code: str | None = None
    message: str
    status: str

    created_at: datetime

    worker_name: str | None = None
    department: str | None = None

    resolved_at: datetime | None = None
    resolution_type: str | None = None
    resolution_note: str | None = None

    escalated_at: datetime | None = None
    escalation_reason: str | None = None

    class Config:
        from_attributes = True


class AlertStatusUpdate(BaseModel):
    status: str