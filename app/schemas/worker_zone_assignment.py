from pydantic import BaseModel


class WorkerZoneAssignmentBase(BaseModel):
    worker_id: int
    zone_id: int
    shift_name: str


class WorkerZoneAssignmentCreate(WorkerZoneAssignmentBase):
    pass


class WorkerZoneAssignmentUpdate(BaseModel):
    worker_id: int | None = None
    zone_id: int | None = None
    shift_name: str | None = None


class WorkerZoneAssignmentResponse(WorkerZoneAssignmentBase):
    id: int

    employee_code: str | None = None
    worker_name: str | None = None
    tag_id: str | None = None
    department: str | None = None

    zone_code: str | None = None
    zone_name: str | None = None
    zone_type: str | None = None

    class Config:
        from_attributes = True