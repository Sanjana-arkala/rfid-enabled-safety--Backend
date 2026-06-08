from datetime import datetime, timezone
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dep import require_roles
from app.core.websocket import manager
from app.db.database import get_db
from app.db.models import RFIDReader, TrackingEvent, Worker, Zone
from app.schemas.tracking import TrackingEventCreate
from app.services.alert_engine import (
    build_alert_message,
    evaluate_tracking_event_alerts,
    get_alert_severity,
)
from app.services.alert_resolution_service import auto_resolve_recovered_alerts
from app.services.auto_close_alert_service import auto_close_worker_zone_alerts
from app.services.buffered_event_service import create_buffered_event

from app.utils.geofence import determine_worker_zone

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tracking", tags=["Tracking"])

def get_zone_center(zone):
    if not zone or not zone.coordinates:
        return None

    coordinates = zone.coordinates

    try:
        if zone.geofence_type == "rectangle":
            sw, ne = coordinates["bounds"]

            return [
                (sw[0] + ne[0]) / 2,
                (sw[1] + ne[1]) / 2,
            ]

        if zone.geofence_type == "circle":
            return coordinates["center"]

        if zone.geofence_type == "polygon":
            points = coordinates["points"]

            x_total = sum(point[0] for point in points)
            y_total = sum(point[1] for point in points)

            return [
                x_total / len(points),
                y_total / len(points),
            ]

    except Exception:
        return None

    return None


@router.post("/events", status_code=status.HTTP_201_CREATED)
async def create_tracking_event(
    payload: TrackingEventCreate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(["safety_director", "shift_supervisor", "it_admin"])
    ),
):
    try:
        logger.info(
            "Tracking event received | tag=%s | reader=%s",
            payload.tag_id,
            payload.reader_code,
        )

        worker = (
            db.query(Worker)
            .filter(Worker.tag_id == payload.tag_id)
            .first()
        )

        if not worker:
            logger.warning(
                "Worker not found | tag=%s",
                payload.tag_id,
            )

            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Worker not found for this RFID tag",
            )

        reader = (
            db.query(RFIDReader)
            .filter(RFIDReader.reader_code == payload.reader_code)
            .first()
        )

        if not reader:
            logger.warning(
                "Reader not found | reader=%s",
                payload.reader_code,
            )

            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="RFID reader not found",
            )

        mapped_zone = reader.zone

        if not mapped_zone:
            logger.warning(
                "Zone not mapped to reader | reader=%s",
                reader.reader_code,
            )

            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Zone not mapped to this reader",
            )

        # For RFID simulation, reader location is treated as worker position.
        # If reader has x/y fields later, we can use those.
        worker_position = get_zone_center(mapped_zone)

        zone = mapped_zone

        if worker_position:
            all_zones = db.query(Zone).all()

            detected_zone = determine_worker_zone(
                worker_position=worker_position,
                zones=all_zones,
            )

            if detected_zone:
                zone = detected_zone

                logger.info(
                    "Dynamic geofence detected | worker=%s | zone=%s",
                    worker.full_name,
                    zone.zone_name,
                )
            else:
                logger.info(
                    "No geofence matched. Using reader mapped zone | reader=%s | zone=%s",
                    reader.reader_code,
                    mapped_zone.zone_name,
                )
        else:
            logger.info(
                "No geofence coordinates found. Using reader mapped zone | reader=%s | zone=%s",
                reader.reader_code,
                mapped_zone.zone_name,
            )

        reader_health = str(reader.health_status or "online").lower()

        if reader_health == "offline":
            buffered_event = create_buffered_event(
                db=db,
                tag_id=worker.tag_id,
                reader_id=reader.id,
                reader_code=reader.reader_code,
                zone_code=zone.zone_code,
                rssi=payload.rssi,
                event_time=datetime.now(timezone.utc),
            )

            logger.warning(
                "Buffered event created | tag=%s | reader=%s",
                worker.tag_id,
                reader.reader_code,
            )

            await manager.broadcast(
                {
                    "type": "buffered_event_created",
                    "event": "buffered_event_created",
                    "message": "RFID event buffered because reader is offline.",
                    "buffered_event_id": buffered_event.id,
                    "worker_name": worker.full_name,
                    "tag_id": worker.tag_id,
                    "reader_code": reader.reader_code,
                    "zone_code": zone.zone_code,
                    "zone_name": zone.zone_name,
                    "rssi": payload.rssi,
                    "sync_status": buffered_event.sync_status,
                    "created_at": str(buffered_event.buffered_at),
                }
            )

            logger.info(
                "Buffered websocket event broadcasted | tag=%s",
                worker.tag_id,
            )

            return {
                "message": "RFID event buffered because reader is offline",
                "buffered": True,
                "buffered_event_id": buffered_event.id,
                "worker_id": worker.id,
                "worker_name": worker.full_name,
                "tag_id": worker.tag_id,
                "department": worker.department,
                "reader_id": reader.id,
                "reader_code": reader.reader_code,
                "zone_code": zone.zone_code,
                "zone_name": zone.zone_name,
                "zone_type": zone.zone_type,
                "rssi": payload.rssi,
                "sync_status": buffered_event.sync_status,
                "created_at": buffered_event.buffered_at,
            }

        tracking_event = TrackingEvent(
            worker_id=worker.id,
            tag_id=worker.tag_id,
            reader_id=reader.id,
            reader_code=reader.reader_code,
            zone_code=zone.zone_code,
            rssi=payload.rssi,
        )

        db.add(tracking_event)
        db.commit()
        db.refresh(tracking_event)

        logger.info(
            "Tracking event stored | worker=%s | zone=%s",
            worker.full_name,
            zone.zone_name,
        )

        alert_result = evaluate_tracking_event_alerts(
            db=db,
            worker=worker,
            zone=zone,
            tracking_event=tracking_event,
        )

        if alert_result["alert_created"]:
            logger.warning(
                "Alert created | type=%s | worker=%s | zone=%s",
                alert_result["alert_type"],
                worker.full_name,
                zone.zone_name,
            )

        worker.status = alert_result["worker_status"]
        worker.current_zone = zone.zone_name
        worker.last_seen_location = reader.location_description
        worker.last_seen_time = tracking_event.created_at

        reader.status = "online"
        reader.health_status = "online"
        reader.last_seen_at = tracking_event.created_at

        db.commit()
        db.refresh(worker)
        db.refresh(reader)

        resolved_alerts = auto_resolve_recovered_alerts(
            db=db,
            worker_id=worker.id,
            current_zone=zone,
        )

        if resolved_alerts:
            logger.info(
                "Recovered alerts resolved | worker=%s | count=%s",
                worker.full_name,
                len(resolved_alerts),
            )

        auto_closed_alerts = auto_close_worker_zone_alerts(
            db=db,
            worker=worker,
            current_zone=zone,
        )

        if auto_closed_alerts:
            logger.info(
                "Alerts auto-closed | worker=%s | count=%s",
                worker.full_name,
                len(auto_closed_alerts),
            )

        is_new_alert = (
            alert_result["alert_created"]
            and not alert_result["duplicate_alert_exists"]
        )

        websocket_message = {
            "type": "alert_created" if is_new_alert else "tracking_update",
            "event": "tracking_update",
            "worker_name": worker.full_name,
            "tag_id": worker.tag_id,
            "department": worker.department,
            "reader_code": reader.reader_code,
            "zone_code": zone.zone_code,
            "zone_name": zone.zone_name,
            "zone_type": zone.zone_type,
            "worker_status": worker.status,
            "alert_created": alert_result["alert_created"],
            "alert_type": alert_result["alert_type"],
            "duplicate_alert_exists": alert_result["duplicate_alert_exists"],
            "auto_closed_count": len(auto_closed_alerts),
            "created_at": str(tracking_event.created_at),
        }

        if is_new_alert:
            websocket_message["alert"] = {
                "alert_type": alert_result["alert_type"],
                "severity": get_alert_severity(
                    alert_result["alert_type"]
                ),
                "worker_name": worker.full_name,
                "tag_id": worker.tag_id,
                "zone_name": zone.zone_name,
                "message": build_alert_message(
                    worker_name=worker.full_name,
                    zone_name=zone.zone_name,
                    alert_type=alert_result["alert_type"],
                    expected_zone_name=alert_result[
                        "expected_zone_name"
                    ],
                ),
            }

        await manager.broadcast(websocket_message)

        logger.info(
            "Tracking websocket event broadcasted | tag=%s",
            worker.tag_id,
        )

        for resolved_alert in resolved_alerts:
            await manager.broadcast(
                {
                    "type": "alert_auto_resolved",
                    "event": "alert_auto_resolved",
                    "alert_id": resolved_alert.id,
                    "alert_type": resolved_alert.alert_type,
                    "worker_name": worker.full_name,
                    "tag_id": worker.tag_id,
                    "zone_code": resolved_alert.zone_code,
                    "status": "resolved",
                    "message": (
                        f"Alert auto-resolved because "
                        f"{worker.full_name} moved to "
                        f"{zone.zone_name}."
                    ),
                }
            )

        for closed_alert in auto_closed_alerts:
            await manager.broadcast(
                {
                    "type": "alert_auto_closed",
                    "event": "alert_auto_closed",
                    "alert_id": closed_alert.id,
                    "alert_type": closed_alert.alert_type,
                    "worker_name": worker.full_name,
                    "tag_id": worker.tag_id,
                    "status": closed_alert.status,
                    "resolved_at": str(closed_alert.resolved_at),
                    "resolution_type": (
                        closed_alert.resolution_type
                    ),
                    "resolution_note": (
                        closed_alert.resolution_note
                    ),
                }
            )

        return {
            "message": "Tracking event processed successfully",
            "buffered": False,
            "event_id": tracking_event.id,
            "worker_id": worker.id,
            "worker_name": worker.full_name,
            "tag_id": worker.tag_id,
            "department": worker.department,
            "reader_id": reader.id,
            "reader_code": reader.reader_code,
            "zone_code": zone.zone_code,
            "zone_name": zone.zone_name,
            "zone_type": zone.zone_type,
            "expected_zone": alert_result[
                "expected_zone_name"
            ],
            "actual_zone": zone.zone_name,
            "access_allowed": alert_result[
                "access_allowed"
            ],
            "expected_zone_match": alert_result[
                "expected_zone_match"
            ],
            "worker_status": worker.status,
            "alert_created": alert_result[
                "alert_created"
            ],
            "alert_type": alert_result["alert_type"],
            "duplicate_alert_exists": alert_result[
                "duplicate_alert_exists"
            ],
            "auto_closed_count": len(auto_closed_alerts),
            "rssi": tracking_event.rssi,
            "created_at": tracking_event.created_at,
        }

    except Exception:
        logger.exception("Tracking event processing failed")
        raise


@router.get("/history/{tag_id}")
def get_tracking_history(
    tag_id: str,
    start_datetime: datetime | None = None,
    end_datetime: datetime | None = None,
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
    logger.info(
        "Tracking history requested | tag=%s",
        tag_id,
    )

    query = (
        db.query(TrackingEvent)
        .filter(TrackingEvent.tag_id == tag_id)
    )

    if start_datetime:
        query = query.filter(
            TrackingEvent.created_at >= start_datetime
        )

    if end_datetime:
        query = query.filter(
            TrackingEvent.created_at <= end_datetime
        )

    events = (
        query.order_by(
            TrackingEvent.created_at.desc()
        ).all()
    )

    logger.info(
        "Tracking history fetched | tag=%s | events=%s",
        tag_id,
        len(events),
    )

    formatted_events = []

    for event in events:
        worker = event.worker

        formatted_events.append(
            {
                "id": event.id,
                "worker_id": event.worker_id,
                "worker_name": worker.full_name if worker else None,
                "department": worker.department if worker else None,
                "shift_name": worker.shift_name if worker else None,
                "tag_id": event.tag_id,
                "reader_id": event.reader_id,
                "reader_code": event.reader_code,
                "zone_code": event.zone_code,
                "rssi": event.rssi,
                "created_at": event.created_at,
            }
        )

    return {
        "tag_id": tag_id,
        "start_datetime": start_datetime,
        "end_datetime": end_datetime,
        "total_events": len(formatted_events),
        "events": formatted_events,
    }