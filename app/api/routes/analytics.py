from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.dep import require_roles
from app.db.database import get_db
from app.db.models import Alert, RFIDReader, RollCall, RollCallDetail, TrackingEvent, Worker, Zone

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"],
)


def get_date_range(days: int = 30):
    end_date = datetime.now(timezone.utc)
    start_date = end_date - timedelta(days=days)
    return start_date, end_date


@router.get("/safety-summary")
def get_safety_summary(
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
    current_month = datetime.now(timezone.utc).month
    current_year = datetime.now(timezone.utc).year

    monthly_alerts = (
        db.query(Alert)
        .filter(
            func.extract("month", Alert.created_at) == current_month,
            func.extract("year", Alert.created_at) == current_year,
        )
        .count()
    )

    critical_alerts = db.query(Alert).filter(Alert.severity == "critical").count()
    high_alerts = db.query(Alert).filter(Alert.severity == "high").count()
    medium_alerts = db.query(Alert).filter(Alert.severity == "medium").count()
    low_alerts = db.query(Alert).filter(Alert.severity == "low").count()

    safe_workers = db.query(Worker).filter(Worker.status == "safe").count()
    warning_workers = db.query(Worker).filter(Worker.status == "warning").count()
    alert_workers = db.query(Worker).filter(Worker.status == "alert").count()
    offline_workers = db.query(Worker).filter(Worker.status == "offline").count()

    online_readers = db.query(RFIDReader).filter(RFIDReader.health_status == "online").count()
    offline_readers = db.query(RFIDReader).filter(RFIDReader.health_status == "offline").count()

    resolved_alerts = db.query(Alert).filter(Alert.status == "resolved").count()
    escalated_alerts = db.query(Alert).filter(Alert.status == "escalated").count()
    auto_resolved_alerts = db.query(Alert).filter(Alert.resolution_type == "auto").count()
    manual_resolved_alerts = db.query(Alert).filter(Alert.resolution_type == "manual").count()

    alerts_by_type = (
        db.query(Alert.alert_type, func.count(Alert.id))
        .group_by(Alert.alert_type)
        .all()
    )

    alerts_by_department = (
        db.query(Worker.department, func.count(Alert.id))
        .join(Worker, Worker.id == Alert.worker_id)
        .group_by(Worker.department)
        .all()
    )

    alerts_by_zone = (
        db.query(Alert.zone_code, func.count(Alert.id))
        .group_by(Alert.zone_code)
        .all()
    )

    zone_occupancy = (
        db.query(Zone.zone_name, Zone.zone_type, func.count(Worker.id))
        .outerjoin(Worker, Worker.current_zone == Zone.zone_name)
        .group_by(Zone.zone_name, Zone.zone_type)
        .all()
    )

    daily_alert_trend = (
        db.query(func.date(Alert.created_at), func.count(Alert.id))
        .group_by(func.date(Alert.created_at))
        .order_by(func.date(Alert.created_at))
        .all()
    )
    open_alerts = (
        db.query(Alert)
        .filter(
            Alert.status.in_(
                [
                    "open",
                    "acknowledged",
                    "under_review",
                ]
            )
        )
        .count()
    )

    resolved_alerts = (
        db.query(Alert)
        .filter(Alert.status == "resolved")
        .count()
    )

    escalated_alerts = (
        db.query(Alert)
        .filter(Alert.status == "escalated")
        .count()
    )

    auto_resolved_alerts = (
        db.query(Alert)
        .filter(Alert.resolution_type == "auto")
        .count()
    )

    manual_resolved_alerts = (
        db.query(Alert)
        .filter(Alert.resolution_type == "manual")
        .count()
    )

    return {
        "summary_cards": {
            "monthly_alerts": monthly_alerts,
            "critical_alerts": critical_alerts,
            "safe_workers": safe_workers,
            "warning_workers": warning_workers,
            "alert_workers": alert_workers,
            "offline_workers": offline_workers,
            "online_readers": online_readers,
            "offline_readers": offline_readers,
            "resolved_alerts": resolved_alerts,
            "escalated_alerts": escalated_alerts,
            "auto_resolved_alerts": auto_resolved_alerts,
            "manual_resolved_alerts": manual_resolved_alerts,
        },
        "alert_severity_chart": [
            {"name": "Critical", "value": critical_alerts},
            {"name": "High", "value": high_alerts},
            {"name": "Medium", "value": medium_alerts},
            {"name": "Low", "value": low_alerts},
        ],
        "worker_status_chart": [
            {"name": "Safe", "value": safe_workers},
            {"name": "Warning", "value": warning_workers},
            {"name": "Alert", "value": alert_workers},
            {"name": "Offline", "value": offline_workers},
        ],
        "reader_health_chart": [
            {"name": "Online", "value": online_readers},
            {"name": "Offline", "value": offline_readers},
        ],
        "alerts_by_type_chart": [
            {"name": alert_type or "Unknown", "value": count}
            for alert_type, count in alerts_by_type
        ],
        "alerts_by_department_chart": [
            {"name": department or "Unknown", "value": count}
            for department, count in alerts_by_department
        ],
        "alerts_by_zone_chart": [
            {"name": zone_code or "Unknown", "value": count}
            for zone_code, count in alerts_by_zone
        ],
        "zone_occupancy_chart": [
            {
                "name": zone_name,
                "zone_type": zone_type,
                "value": count,
            }
            for zone_name, zone_type, count in zone_occupancy
        ],
        "daily_alert_trend_chart": [
            {
                "date": str(date),
                "count": count,
            }
            for date, count in daily_alert_trend
        ],
        "alert_lifecycle_chart": [
            {"name": "Open", "value": open_alerts},
            {"name": "Resolved", "value": resolved_alerts},
            {"name": "Escalated", "value": escalated_alerts},
            {"name": "Auto Resolved", "value": auto_resolved_alerts},
            {"name": "Manual Resolved", "value": manual_resolved_alerts},
   ],
    }


@router.get("/zone-occupancy")
def get_zone_occupancy_analytics(
    days: int = 1,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(["safety_director", "shift_supervisor", "it_admin", "auditor"])
    ),
):
    start_date, end_date = get_date_range(days)

    zones = db.query(Zone).all()

    result = []

    for zone in zones:
        total_events = (
            db.query(TrackingEvent)
            .filter(
                TrackingEvent.zone_code == zone.zone_code,
                TrackingEvent.created_at >= start_date,
                TrackingEvent.created_at <= end_date,
            )
            .count()
        )

        current_occupancy = (
            db.query(Worker)
            .filter(Worker.current_zone == zone.zone_name)
            .count()
        )

        result.append(
            {
                "zone_code": zone.zone_code,
                "zone_name": zone.zone_name,
                "zone_type": zone.zone_type,
                "total_visits": total_events,
                "current_occupancy": current_occupancy,
                "estimated_time_spent_minutes": total_events * 2,
                "heat_level": (
                    "high"
                    if total_events >= 20
                    else "medium"
                    if total_events >= 10
                    else "low"
                ),
            }
        )

    return {
        "report_name": "Zone Occupancy Heatmap",
        "frequency": "Real-time & Daily",
        "days": days,
        "start_datetime": start_date,
        "end_datetime": end_date,
        "zones": result,
    }


@router.get("/safety-violation-log")
def get_safety_violation_log_analytics(
    days: int = 1,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(["safety_director", "shift_supervisor", "it_admin", "auditor"])
    ),
):
    start_date, end_date = get_date_range(days)

    alerts = (
        db.query(Alert)
        .filter(
            Alert.created_at >= start_date,
            Alert.created_at <= end_date,
        )
        .order_by(Alert.created_at.desc())
        .all()
    )

    unauthorized_entries = len(
        [alert for alert in alerts if alert.alert_type in ["unauthorized_zone", "restricted_zone", "unexpected_zone"]]
    )

    man_down_events = len(
        [alert for alert in alerts if alert.alert_type == "man_down"]
    )

    late_evacuation_events = len(
        [alert for alert in alerts if alert.alert_type in ["missing_worker", "late_evacuation"]]
    )

    return {
        "report_name": "Safety Violation Log",
        "frequency": "Daily",
        "days": days,
        "summary": {
            "total_violations": len(alerts),
            "unauthorized_entries": unauthorized_entries,
            "man_down_events": man_down_events,
            "late_evacuation_events": late_evacuation_events,
        },
        "violations": [
            {
                "alert_id": alert.id,
                "worker_name": alert.worker.full_name if alert.worker else None,
                "tag_id": alert.tag_id,
                "alert_type": alert.alert_type,
                "severity": alert.severity,
                "zone_code": alert.zone_code,
                "status": alert.status,
                "message": alert.message,
                "created_at": alert.created_at,
            }
            for alert in alerts
        ],
    }


@router.get("/muster-completion")
def get_muster_completion_analytics(
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(["safety_director", "shift_supervisor", "it_admin", "auditor"])
    ),
):
    roll_calls = db.query(RollCall).order_by(RollCall.started_at.desc()).all()

    result = []

    for roll_call in roll_calls:
        accounted_percentage = 0

        if roll_call.total_workers and roll_call.total_workers > 0:
            accounted_percentage = round(
                (roll_call.accounted_workers / roll_call.total_workers) * 100,
                2,
            )

        time_to_accountability_seconds = None

        if roll_call.started_at and roll_call.completed_at:
            time_to_accountability_seconds = int(
                (roll_call.completed_at - roll_call.started_at).total_seconds()
            )

        missing_details = (
            db.query(RollCallDetail)
            .filter(
                RollCallDetail.roll_call_id == roll_call.id,
                RollCallDetail.status == "missing",
            )
            .all()
        )

        result.append(
            {
                "roll_call_id": roll_call.id,
                "status": roll_call.status,
                "total_workers": roll_call.total_workers,
                "accounted_workers": roll_call.accounted_workers,
                "missing_workers": roll_call.missing_workers,
                "accounted_percentage": accounted_percentage,
                "time_to_full_accountability_seconds": time_to_accountability_seconds,
                "started_at": roll_call.started_at,
                "completed_at": roll_call.completed_at,
                "missing_worker_list": [
                    {
                        "worker_name": detail.worker_name,
                        "tag_id": detail.tag_id,
                        "department": detail.department,
                        "last_seen_zone": detail.last_seen_zone,
                        "last_seen_time": detail.last_seen_time,
                    }
                    for detail in missing_details
                ],
            }
        )

    return {
        "report_name": "Muster Completion Report",
        "frequency": "Per Drill / Incident",
        "roll_calls": result,
    }


@router.get("/tag-health")
def get_tag_health_analytics(
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(["safety_director", "shift_supervisor", "it_admin", "auditor"])
    ),
):
    inactive_cutoff = datetime.now(timezone.utc) - timedelta(hours=8)

    workers = db.query(Worker).order_by(Worker.full_name.asc()).all()

    low_battery_tags = []
    inactive_tags = []
    all_tags = []

    for worker in workers:
        is_low_battery = (
            worker.tag_battery_level is not None
            and worker.tag_battery_level < 20
        )

        is_inactive = (
            worker.last_seen_time is None
            or worker.last_seen_time < inactive_cutoff
        )

        tag_record = {
            "worker_id": worker.id,
            "worker_name": worker.full_name,
            "employee_code": worker.employee_code,
            "department": worker.department,
            "tag_id": worker.tag_id,
            "battery_level": worker.tag_battery_level,
            "tag_health_status": worker.tag_health_status,
            "current_zone": worker.current_zone,
            "last_seen_time": worker.last_seen_time,
            "is_low_battery": is_low_battery,
            "is_inactive_more_than_one_shift": is_inactive,
        }

        all_tags.append(tag_record)

        if is_low_battery:
            low_battery_tags.append(tag_record)

        if is_inactive:
            inactive_tags.append(tag_record)

    return {
        "report_name": "Tag Health Report",
        "frequency": "Weekly",
        "summary": {
            "total_tags": len(all_tags),
            "low_battery_tags": len(low_battery_tags),
            "inactive_tags": len(inactive_tags),
        },
        "low_battery_tags": low_battery_tags,
        "inactive_tags": inactive_tags,
        "all_tags": all_tags,
    }


@router.get("/regulatory-compliance")
def get_regulatory_compliance_analytics(
    days: int = 30,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(["safety_director", "auditor"])
    ),
):
    start_date, end_date = get_date_range(days)

    zone_access_logs = (
        db.query(TrackingEvent)
        .filter(
            TrackingEvent.created_at >= start_date,
            TrackingEvent.created_at <= end_date,
        )
        .count()
    )

    safety_violations = (
        db.query(Alert)
        .filter(
            Alert.created_at >= start_date,
            Alert.created_at <= end_date,
        )
        .count()
    )

    emergency_drills = (
        db.query(RollCall)
        .filter(
            RollCall.started_at >= start_date,
            RollCall.started_at <= end_date,
        )
        .count()
    )

    completed_roll_calls = (
        db.query(RollCall)
        .filter(
            RollCall.started_at >= start_date,
            RollCall.started_at <= end_date,
            RollCall.status == "completed",
        )
        .count()
    )

    open_alerts = (
        db.query(Alert)
        .filter(Alert.status.in_(["open", "acknowledged"]))
        .count()
    )

    compliance_score = 100

    if safety_violations > 0:
        compliance_score -= min(safety_violations * 2, 30)

    if open_alerts > 0:
        compliance_score -= min(open_alerts * 3, 20)

    if emergency_drills > 0 and completed_roll_calls < emergency_drills:
        compliance_score -= 10

    compliance_score = max(compliance_score, 0)

    return {
        "report_name": "Regulatory Compliance Report",
        "frequency": "Monthly",
        "days": days,
        "summary": {
            "zone_access_logs": zone_access_logs,
            "safety_violations": safety_violations,
            "emergency_drills": emergency_drills,
            "completed_roll_calls": completed_roll_calls,
            "open_alerts": open_alerts,
            "compliance_score": compliance_score,
        },
        "status": (
            "Good"
            if compliance_score >= 80
            else "Needs Attention"
            if compliance_score >= 60
            else "Critical"
        ),
    }