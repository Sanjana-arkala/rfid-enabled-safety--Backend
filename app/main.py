from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings
#from app.services.reader_health_scheduler import (
  #  start_reader_health_scheduler,
   # stop_reader_health_scheduler,
#)
from app.core.logging_config import setup_logging

from app.services.retention_cleanup_scheduler import (
    start_retention_cleanup_scheduler,
    stop_retention_cleanup_scheduler,
)
from app.jobs.alert_escalation_scheduler import (
    start_alert_escalation_scheduler,
    stop_alert_escalation_scheduler,
)
from app.services.buffered_event_sync_scheduler import (
    start_buffered_event_sync_scheduler,
    stop_buffered_event_sync_scheduler,
)
from app.services.man_down_scheduler import (
    start_man_down_scheduler,
    stop_man_down_scheduler,
)

setup_logging()
app = FastAPI(title=settings.PROJECT_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.on_event("startup")
def startup_event():
    # start_reader_health_scheduler()
    start_retention_cleanup_scheduler()
    start_alert_escalation_scheduler()
    start_buffered_event_sync_scheduler()
    start_man_down_scheduler()  
    print("[Startup] Reader health scheduler started")
    print("[Startup] Retention cleanup scheduler started")
    print("[Startup] Alert escalation scheduler started")
    print("[Startup] Buffered event sync scheduler started")
    print("[Startup] Man down scheduler started")


@app.on_event("shutdown")
def shutdown_event():
    # stop_reader_health_scheduler()
    stop_retention_cleanup_scheduler()
    stop_alert_escalation_scheduler()
    stop_buffered_event_sync_scheduler()
    stop_man_down_scheduler()
    print("[Shutdown] Schedulers stopped")


@app.get("/")
def root():
    return {
        "message": "Welcome to RFID Safety Dashboard Backend"
    }