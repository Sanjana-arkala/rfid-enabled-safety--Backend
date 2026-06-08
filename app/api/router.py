from fastapi import APIRouter

from app.api.routes.workers import router as workers_router
from app.api.routes.zones import router as zones_router
from app.api.routes.readers import router as readers_router
from app.api.routes.zone_access_controls import router as zone_access_controls_router
from app.api.routes.worker_zone_assignments import router as worker_zone_assignments_router
from app.api.routes.tracking import router as tracking_router
from app.api.routes.alerts import router as alerts_router
from app.api.routes.alert_comments import router as alert_comments_router
from app.api.routes.rollcall import router as rollcall_router
from app.api.routes.auth import router as auth_router
from app.api.routes.websocket import router as websocket_router
from app.api.routes.reports import router as reports_router
from app.api.routes.fire_alarm import router as fire_alarm_router
from app.api.routes.incident_webhook import router as incident_webhook_router
from app.api.routes.hr import router as hr_router
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.zone_occupancy import router as zone_occupancy_router
from app.api.routes.system_health import router as system_health_router
from app.api.routes.data_retention import router as data_retention_router 
from app.api.routes.notifications import router as notifications_router
from app.api.routes.tag_health import router as tag_health_router 
from app.api.routes.analytics import router as analytics_router 
from app.api.routes.heatmap import router as heatmap_router
from app.api.routes.system_tasks import router as system_tasks_router
from app.api.routes.audit_logs import router as audit_logs_router


api_router = APIRouter()

api_router.include_router(workers_router)
api_router.include_router(zones_router)
api_router.include_router(readers_router)
api_router.include_router(zone_access_controls_router)
api_router.include_router(worker_zone_assignments_router)
api_router.include_router(tracking_router)
api_router.include_router(alerts_router)
api_router.include_router(alert_comments_router)
api_router.include_router(rollcall_router)
api_router.include_router(auth_router)
api_router.include_router(websocket_router)
api_router.include_router(reports_router)
api_router.include_router(fire_alarm_router)
api_router.include_router(incident_webhook_router)
api_router.include_router(hr_router)
api_router.include_router(dashboard_router)
api_router.include_router(zone_occupancy_router)
api_router.include_router(system_health_router)
api_router.include_router(data_retention_router)
api_router.include_router(notifications_router) 
api_router.include_router(tag_health_router)
api_router.include_router(analytics_router)
api_router.include_router(heatmap_router)
api_router.include_router(system_tasks_router)  
api_router.include_router(audit_logs_router)

@api_router.get("/health")
def health_check():
    return {
        "status": "ok",
        "message": "RFID Safety Backend is running",
    }