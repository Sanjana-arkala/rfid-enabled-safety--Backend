from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dep import require_roles
from app.db.database import get_db
from app.db.models import NotificationLog


router = APIRouter(
    prefix="/notifications",
    tags=["Notifications"],
)


@router.get("/")
def get_notification_logs(
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            [
                "safety_director",
                "shift_supervisor",
                "auditor",
            ]
        )
    ),
):
    logs = (
        db.query(NotificationLog)
        .order_by(NotificationLog.created_at.desc())
        .all()
    )

    return logs