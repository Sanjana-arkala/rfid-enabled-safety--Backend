from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dep import require_roles
from app.db.database import get_db
from app.db.models import Alert, AlertComment, User
from app.schemas.alert_comment import (
    AlertCommentCreate,
    AlertCommentResponse,
)


router = APIRouter(
    prefix="/alert-comments",
    tags=["Alert Comments"],
)


def build_comment_response(comment: AlertComment):
    return {
        "id": comment.id,
        "alert_id": comment.alert_id,
        "user_id": comment.user_id,
        "comment": comment.comment,
        "created_at": comment.created_at,
        "user_name": comment.user.full_name if comment.user else None,
        "user_role": comment.user.role if comment.user else None,
    }


@router.post(
    "/",
    response_model=AlertCommentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_alert_comment(
    payload: AlertCommentCreate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            [
                "safety_director",
                "shift_supervisor",
            ]
        )
    ),
):
    alert = (
        db.query(Alert)
        .filter(Alert.id == payload.alert_id)
        .first()
    )

    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found",
        )

    comment = AlertComment(
    alert_id=payload.alert_id,
    user_id=current_user.id,
    comment=payload.comment,
    )

    db.add(comment)
    db.commit()
    db.refresh(comment)

    return build_comment_response(comment)


@router.get("/", response_model=list[AlertCommentResponse])
def get_all_alert_comments(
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
    comments = (
        db.query(AlertComment)
        .order_by(AlertComment.created_at.desc())
        .all()
    )

    return [build_comment_response(comment) for comment in comments]


@router.get("/alert/{alert_id}", response_model=list[AlertCommentResponse])
def get_comments_by_alert(
    alert_id: int,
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
    alert = (
        db.query(Alert)
        .filter(Alert.id == alert_id)
        .first()
    )

    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found",
        )

    comments = (
        db.query(AlertComment)
        .filter(AlertComment.alert_id == alert_id)
        .order_by(AlertComment.created_at.asc())
        .all()
    )

    return [build_comment_response(comment) for comment in comments]


@router.delete("/{comment_id}")
def delete_alert_comment(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            [
                "safety_director",
            ]
        )
    ),
):
    comment = (
        db.query(AlertComment)
        .filter(AlertComment.id == comment_id)
        .first()
    )

    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert comment not found",
        )

    db.delete(comment)
    db.commit()

    return {
        "message": "Alert comment deleted successfully"
    }