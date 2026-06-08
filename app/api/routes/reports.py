import csv
from datetime import datetime
from io import BytesIO, StringIO

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.api.dep import require_roles
from app.db.database import get_db
from app.db.models import Alert, RollCall, RollCallDetail, TrackingEvent, Worker
from app.services.audit_service import create_audit_log


router = APIRouter(
    prefix="/reports",
    tags=["Reports"],
)


def apply_date_filter(query, model, start_datetime, end_datetime):
    if start_datetime:
        query = query.filter(model.created_at >= start_datetime)

    if end_datetime:
        query = query.filter(model.created_at <= end_datetime)

    return query


def csv_response(output: StringIO, filename: str):
    output.seek(0)

    return StreamingResponse(
        output,
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        },
    )


def pdf_response(buffer: BytesIO, filename: str):
    buffer.seek(0)

    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        },
    )


@router.get("/safety-violations/csv")
def export_safety_violations_csv(
    start_datetime: datetime | None = None,
    end_datetime: datetime | None = None,
    alert_type: str | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(["safety_director", "auditor"])),
):
    query = db.query(Alert)
    query = apply_date_filter(query, Alert, start_datetime, end_datetime)

    if alert_type:
        query = query.filter(Alert.alert_type == alert_type)

    alerts = query.order_by(Alert.created_at.desc()).all()

    output = StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Alert ID",
        "Worker ID",
        "Tag ID",
        "Worker Name",
        "Department",
        "Alert Type",
        "Severity",
        "Zone Code",
        "Message",
        "Status",
        "Created At",
    ])

    for alert in alerts:
        writer.writerow([
            alert.id,
            alert.worker_id,
            alert.tag_id,
            alert.worker.full_name if alert.worker else "",
            alert.worker.department if alert.worker else "",
            alert.alert_type,
            alert.severity,
            alert.zone_code,
            alert.message,
            alert.status,
            alert.created_at,
        ])

    create_audit_log(
        db=db,
        user=current_user,
        action="report_downloaded",
        module="reports",
        entity_type="report",
        description="Safety violation CSV report downloaded",
    )

    return csv_response(output, "safety_violations_report.csv")


@router.get("/safety-violations/pdf")
def export_safety_violations_pdf(
    start_datetime: datetime | None = None,
    end_datetime: datetime | None = None,
    alert_type: str | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(["safety_director", "auditor"])),
):
    query = db.query(Alert)
    query = apply_date_filter(query, Alert, start_datetime, end_datetime)

    if alert_type:
        query = query.filter(Alert.alert_type == alert_type)

    alerts = query.order_by(Alert.created_at.desc()).all()

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter))
    elements = []
    styles = getSampleStyleSheet()

    elements.append(Paragraph("Safety Violations Report", styles["Title"]))
    elements.append(Spacer(1, 12))

    table_data = [[
        "ID",
        "Worker",
        "Tag",
        "Type",
        "Severity",
        "Zone",
        "Status",
        "Created At",
    ]]

    for alert in alerts:
        table_data.append([
            str(alert.id),
            alert.worker.full_name if alert.worker else "",
            alert.tag_id,
            alert.alert_type,
            alert.severity,
            alert.zone_code or "",
            alert.status,
            str(alert.created_at),
        ])

    table = Table(table_data, repeatRows=1)

    table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
        ])
    )

    elements.append(table)
    doc.build(elements)

    create_audit_log(
        db=db,
        user=current_user,
        action="report_downloaded",
        module="reports",
        entity_type="report",
        description="Safety violation PDF report downloaded",
    )

    return pdf_response(buffer, "safety_violations_report.pdf")


@router.get("/rollcalls/{roll_call_id}/csv")
def export_roll_call_csv(
    roll_call_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(["safety_director", "auditor"])),
):
    roll_call = db.query(RollCall).filter(RollCall.id == roll_call_id).first()

    if not roll_call:
        raise HTTPException(status_code=404, detail="Roll-call not found")

    details = (
        db.query(RollCallDetail)
        .filter(RollCallDetail.roll_call_id == roll_call_id)
        .all()
    )

    output = StringIO()
    writer = csv.writer(output)

    writer.writerow(["Emergency Roll Call Summary"])
    writer.writerow(["Roll Call ID", roll_call.id])
    writer.writerow(["Status", roll_call.status])
    writer.writerow(["Total Workers", roll_call.total_workers])
    writer.writerow(["Accounted Workers", roll_call.accounted_workers])
    writer.writerow(["Missing Workers", roll_call.missing_workers])
    writer.writerow(["Started At", roll_call.started_at])
    writer.writerow(["Completed At", roll_call.completed_at])
    writer.writerow([])

    writer.writerow([
        "Worker ID",
        "Tag ID",
        "Worker Name",
        "Department",
        "Last Seen Zone",
        "Last Seen Location",
        "Last Seen Time",
        "Status",
    ])

    for detail in details:
        writer.writerow([
            detail.worker_id,
            detail.tag_id,
            detail.worker_name,
            detail.department,
            detail.last_seen_zone,
            detail.last_seen_location,
            detail.last_seen_time,
            detail.status,
        ])

    create_audit_log(
        db=db,
        user=current_user,
        action="report_downloaded",
        module="reports",
        entity_type="roll_call",
        entity_id=roll_call.id,
        description=f"Roll-call CSV report downloaded for roll_call_id={roll_call.id}",
    )

    return csv_response(output, f"roll_call_{roll_call_id}.csv")


@router.get("/rollcalls/{roll_call_id}/pdf")
def export_roll_call_pdf(
    roll_call_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(["safety_director", "auditor"])),
):
    roll_call = db.query(RollCall).filter(RollCall.id == roll_call_id).first()

    if not roll_call:
        raise HTTPException(status_code=404, detail="Roll-call not found")

    details = (
        db.query(RollCallDetail)
        .filter(RollCallDetail.roll_call_id == roll_call_id)
        .all()
    )

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter))
    elements = []
    styles = getSampleStyleSheet()

    elements.append(Paragraph(f"Emergency Roll Call Report #{roll_call.id}", styles["Title"]))
    elements.append(Spacer(1, 12))

    elements.append(
        Paragraph(
            f"""
            Total Workers: {roll_call.total_workers}<br/>
            Accounted Workers: {roll_call.accounted_workers}<br/>
            Missing Workers: {roll_call.missing_workers}<br/>
            Status: {roll_call.status}<br/>
            Started At: {roll_call.started_at}<br/>
            Completed At: {roll_call.completed_at}
            """,
            styles["BodyText"],
        )
    )

    elements.append(Spacer(1, 12))

    table_data = [[
        "Worker",
        "Tag",
        "Department",
        "Last Seen Zone",
        "Last Seen Location",
        "Status",
    ]]

    for detail in details:
        table_data.append([
            detail.worker_name,
            detail.tag_id,
            detail.department,
            detail.last_seen_zone or "",
            detail.last_seen_location or "",
            detail.status,
        ])

    table = Table(table_data, repeatRows=1)

    table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("BACKGROUND", (0, 1), (-1, -1), colors.lightgrey),
        ])
    )

    elements.append(table)
    doc.build(elements)

    create_audit_log(
        db=db,
        user=current_user,
        action="report_downloaded",
        module="reports",
        entity_type="roll_call",
        entity_id=roll_call.id,
        description=f"Roll-call PDF report downloaded for roll_call_id={roll_call.id}",
    )

    return pdf_response(buffer, f"roll_call_{roll_call_id}.pdf")


@router.get("/tracking-history/{tag_id}/csv")
def export_tracking_history_csv(
    tag_id: str,
    start_datetime: datetime | None = None,
    end_datetime: datetime | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(["safety_director", "auditor"])),
):
    query = db.query(TrackingEvent).filter(TrackingEvent.tag_id == tag_id)
    query = apply_date_filter(query, TrackingEvent, start_datetime, end_datetime)

    events = query.order_by(TrackingEvent.created_at.desc()).all()

    output = StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Event ID",
        "Reader",
        "Zone",
        "RSSI",
        "Created At",
    ])

    for event in events:
        writer.writerow([
        event.id,
        event.reader_code,
        event.zone_code,
        event.rssi,
        event.created_at,
    ])
    create_audit_log(
        db=db,
        user=current_user,
        action="report_downloaded",
        module="reports",
        entity_type="tracking_history",
        description=f"Tracking history CSV report downloaded for tag_id={tag_id}",
    )

    return csv_response(output, f"tracking_history_{tag_id}.csv")


@router.get("/tracking-history/{tag_id}/pdf")
def export_tracking_history_pdf(
    tag_id: str,
    start_datetime: datetime | None = None,
    end_datetime: datetime | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(["safety_director", "auditor"])),
):
    query = db.query(TrackingEvent).filter(TrackingEvent.tag_id == tag_id)
    query = apply_date_filter(query, TrackingEvent, start_datetime, end_datetime)

    events = query.order_by(TrackingEvent.created_at.desc()).all()

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter))
    elements = []
    styles = getSampleStyleSheet()

    elements.append(Paragraph(f"Tracking History Report - {tag_id}", styles["Title"]))
    elements.append(Spacer(1, 12))

    elements.append(
        Paragraph(
            f"Tag ID: <b>{tag_id}</b> &nbsp;&nbsp;&nbsp; Total Records: <b>{len(events)}</b>",
            styles["BodyText"],
        )
    )

    elements.append(Spacer(1, 12))

    table_data = [[
        "Event ID",
        "Reader",
        "Zone",
        "RSSI",
        "Created At",
    ]]

    for event in events:
        table_data.append([
        str(event.id),
        event.reader_code,
        event.zone_code,
        str(event.rssi),
        str(event.created_at),
    ])
    table = Table(
        table_data,
        repeatRows=1,
        colWidths=[70, 120, 100, 70, 260],
    )

    table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.darkgreen),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("BACKGROUND", (0, 1), (-1, -1), colors.lightgrey),
        ])
    )

    elements.append(table)
    doc.build(elements)

    create_audit_log(
        db=db,
        user=current_user,
        action="report_downloaded",
        module="reports",
        entity_type="tracking_history",
        description=f"Tracking history PDF report downloaded for tag_id={tag_id}",
    )

    return pdf_response(buffer, f"tracking_history_{tag_id}.pdf")


@router.get("/tag-health/csv")
def export_tag_health_csv(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(["safety_director", "auditor"])),
):
    workers = db.query(Worker).order_by(Worker.full_name.asc()).all()

    output = StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Worker ID",
        "Employee Code",
        "Worker Name",
        "Tag ID",
        "Department",
        "Battery Level",
        "Tag Health Status",
        "Current Zone",
        "Last Seen Time",
    ])

    for worker in workers:
        writer.writerow([
            worker.id,
            worker.employee_code,
            worker.full_name,
            worker.tag_id,
            worker.department,
            worker.tag_battery_level,
            worker.tag_health_status,
            worker.current_zone,
            worker.last_seen_time,
        ])

    create_audit_log(
        db=db,
        user=current_user,
        action="report_downloaded",
        module="reports",
        entity_type="tag_health",
        description="Tag health CSV report downloaded",
    )

    return csv_response(output, "tag_health_report.csv")


@router.get("/tag-health/pdf")
def export_tag_health_pdf(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(["safety_director", "auditor"])),
):
    workers = db.query(Worker).order_by(Worker.full_name.asc()).all()

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter))
    elements = []
    styles = getSampleStyleSheet()

    elements.append(Paragraph("RFID Tag Health Report", styles["Title"]))
    elements.append(Spacer(1, 12))

    table_data = [[
        "Worker",
        "Tag",
        "Department",
        "Battery",
        "Health",
        "Current Zone",
        "Last Seen",
    ]]

    for worker in workers:
        table_data.append([
            worker.full_name,
            worker.tag_id,
            worker.department,
            f"{worker.tag_battery_level}%",
            worker.tag_health_status,
            worker.current_zone or "",
            str(worker.last_seen_time or ""),
        ])

    table = Table(table_data, repeatRows=1)

    table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.darkorange),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("BACKGROUND", (0, 1), (-1, -1), colors.lightgrey),
        ])
    )

    elements.append(table)
    doc.build(elements)

    create_audit_log(
        db=db,
        user=current_user,
        action="report_downloaded",
        module="reports",
        entity_type="tag_health",
        description="Tag health PDF report downloaded",
    )

    return pdf_response(buffer, "tag_health_report.pdf")