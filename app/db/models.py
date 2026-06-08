from datetime import datetime,timezone

from sqlalchemy import Boolean, Column, DateTime, Integer, String, func
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Boolean,
    ForeignKey,
    func,
)
from sqlalchemy import JSON

from sqlalchemy.orm import relationship

from app.db.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    full_name = Column(String, nullable=False)

    email = Column(
        String,
        unique=True,
        index=True,
        nullable=False,
    )

    password_hash = Column(
        String,
        nullable=False,
    )

    role = Column(
        String,
        nullable=False,
    )

    is_active = Column(
        Boolean,
        default=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )

class Worker(Base):
    __tablename__ = "workers"

    id = Column(Integer, primary_key=True, index=True)

    employee_code = Column(String, unique=True, index=True, nullable=False)

    full_name = Column(String, nullable=False)

    tag_id = Column(String, unique=True, index=True, nullable=False)

    department = Column(String, nullable=False)

    shift_name = Column(String, nullable=False)

    status = Column(String, default="offline")

    current_zone = Column(String, nullable=True)

    last_seen_location = Column(String, nullable=True)

    last_seen_time = Column(DateTime(timezone=True), nullable=True)

    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    tag_battery_level = Column(Integer, default=100)

    tag_health_status = Column(String, default="active")

class Zone(Base):
    __tablename__ = "zones"

    id = Column(Integer, primary_key=True, index=True)

    zone_code = Column(String, unique=True, index=True, nullable=False)

    zone_name = Column(String, nullable=False)

    zone_type = Column(String, nullable=False)

    description = Column(String, nullable=True)

    geofence_type = Column(String, default="rectangle", nullable=False)

    coordinates = Column(JSON, nullable=True)

    access_controls = relationship(
    "ZoneAccessControl",
    back_populates="zone",
)

class RFIDReader(Base):
    __tablename__ = "rfid_readers"

    id = Column(Integer, primary_key=True, index=True)

    reader_code = Column(String, unique=True, index=True, nullable=False)

    reader_name = Column(String, nullable=False)

    status = Column(String, default="online")

    zone_id = Column(Integer, ForeignKey("zones.id"), nullable=False)

    location_description = Column(String, nullable=True)

    last_seen_at = Column(DateTime(timezone=True), nullable=True)

    health_status = Column(String, default="offline")

    zone = relationship("Zone")

class ZoneAccessControl(Base):
    __tablename__ = "zone_access_controls"

    id = Column(Integer, primary_key=True, index=True)

    zone_id = Column(Integer, ForeignKey("zones.id"), nullable=False)

    allowed_department = Column(String, nullable=False)

    zone = relationship(
    "Zone",
    back_populates="access_controls",
)

class WorkerZoneAssignment(Base):
    __tablename__ = "worker_zone_assignments"

    id = Column(Integer, primary_key=True, index=True)

    worker_id = Column(Integer, ForeignKey("workers.id"), nullable=False)

    zone_id = Column(Integer, ForeignKey("zones.id"), nullable=False)

    shift_name = Column(String, nullable=False)

    worker = relationship("Worker")

    zone = relationship("Zone")

class TrackingEvent(Base):
    __tablename__ = "tracking_events"

    id = Column(Integer, primary_key=True, index=True)

    worker_id = Column(Integer, ForeignKey("workers.id"), nullable=False)

    tag_id = Column(String, nullable=False)

    reader_id = Column(Integer, ForeignKey("rfid_readers.id"), nullable=False)

    reader_code = Column(String, nullable=False)

    zone_code = Column(String, nullable=False)

    rssi = Column(Integer, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    worker = relationship("Worker")

    reader = relationship("RFIDReader")

class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)

    worker_id = Column(Integer, ForeignKey("workers.id"), nullable=False)

    tag_id = Column(String, nullable=False)

    alert_type = Column(String, nullable=False)

    severity = Column(String, nullable=False)

    zone_code = Column(String, nullable=True)

    message = Column(String, nullable=False)

    status = Column(String, default="open")

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    worker = relationship("Worker")

    escalated_at = Column(DateTime(timezone=True), nullable=True)

    escalation_reason = Column(String, nullable=True)

    resolved_at = Column(DateTime(timezone=True), nullable=True)

    resolution_type = Column(String, nullable=True)  # manual / auto

    resolution_note = Column(String, nullable=True)

class AlertComment(Base):
    __tablename__ = "alert_comments"

    id = Column(Integer, primary_key=True, index=True)

    alert_id = Column(Integer, ForeignKey("alerts.id"), nullable=False)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    comment = Column(String, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    alert = relationship("Alert")

    user = relationship("User")

class RollCall(Base):
    __tablename__ = "roll_calls"

    id = Column(Integer, primary_key=True, index=True)

    status = Column(String, default="active")

    total_workers = Column(Integer, default=0)

    accounted_workers = Column(Integer, default=0)

    missing_workers = Column(Integer, default=0)

    started_at = Column(DateTime(timezone=True), server_default=func.now())

    completed_at = Column(DateTime(timezone=True), nullable=True)


class RollCallDetail(Base):
    __tablename__ = "roll_call_details"

    id = Column(Integer, primary_key=True, index=True)

    roll_call_id = Column(Integer, ForeignKey("roll_calls.id"), nullable=False)

    worker_id = Column(Integer, ForeignKey("workers.id"), nullable=False)

    tag_id = Column(String, nullable=False)

    worker_name = Column(String, nullable=False)

    department = Column(String, nullable=False)

    last_seen_zone = Column(String, nullable=True)

    last_seen_location = Column(String, nullable=True)

    last_seen_time = Column(DateTime(timezone=True), nullable=True)

    status = Column(String, nullable=False)

    roll_call = relationship("RollCall")

    worker = relationship("Worker")

class NotificationLog(Base):
    __tablename__ = "notification_logs"

    id = Column(Integer, primary_key=True, index=True)

    alert_id = Column(
        Integer,
        ForeignKey("alerts.id", ondelete="CASCADE"),
        nullable=False,
    )

    notification_type = Column(String, nullable=False)
    recipient = Column(String, nullable=False)

    message = Column(String, nullable=False)

    delivery_status = Column(
        String,
        default="sent",
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

class IncidentWebhookLog(Base):
    __tablename__ = "incident_webhook_logs"

    id = Column(Integer, primary_key=True, index=True)

    alert_id = Column(
        Integer,
        ForeignKey("alerts.id", ondelete="CASCADE"),
        nullable=False,
    )

    external_system = Column(String, default="Mock Incident Management System")

    payload_summary = Column(String, nullable=False)

    delivery_status = Column(String, default="sent")

    retry_count = Column(Integer, default=0)

    error_message = Column(String, nullable=True)

    sent_at = Column(DateTime(timezone=True), server_default=func.now())

    alert = relationship("Alert")

class HRSyncLog(Base):
    __tablename__ = "hr_sync_logs"

    id = Column(Integer, primary_key=True, index=True)

    sync_type = Column(String, nullable=False)

    source_system = Column(String, default="Mock HR Management System")

    records_processed = Column(Integer, default=0)

    sync_status = Column(String, default="success")

    message = Column(String, nullable=True)

    synced_at = Column(DateTime(timezone=True), server_default=func.now())

class BufferedRFIDEvent(Base):
    __tablename__ = "buffered_rfid_events"

    id = Column(Integer, primary_key=True, index=True)

    tag_id = Column(String, nullable=False)

    reader_id = Column(
        Integer,
        ForeignKey("rfid_readers.id"),
        nullable=True,
    )

    reader_code = Column(String, nullable=True)
    zone_code = Column(String, nullable=True)

    rssi = Column(Integer, nullable=True)

    event_time = Column(DateTime(timezone=True), nullable=False)

    buffered_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )

    sync_status = Column(String, default="pending")

    synced_at = Column(DateTime(timezone=True), nullable=True)

    error_message = Column(String, nullable=True)

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    user_email = Column(String, nullable=True)
    user_role = Column(String, nullable=True)

    action = Column(String, nullable=False)
    module = Column(String, nullable=False)

    entity_type = Column(String, nullable=True)
    entity_id = Column(Integer, nullable=True)

    description = Column(String, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )

    user = relationship("User")