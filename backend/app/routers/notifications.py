from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.database import get_db
from app.db.models import Notification, Scholarship, User

router = APIRouter(prefix="/api/notifications", tags=["Smart Notifications"])


def _sync_deadline_reminders(user: User, db: Session):
    if user.role != "student":
        return
    today = datetime.now().date()
    existing_titles = {
        n.title
        for n in db.query(Notification).filter(Notification.user_id == user.id).all()
    }
    for sch in db.query(Scholarship).all():
        try:
            due = datetime.strptime(sch.last_date, "%Y-%m-%d").date()
        except Exception:
            continue
        days_left = (due - today).days
        if 0 <= days_left <= 45:
            title = f"Deadline Approaching: {sch.name}"
            if title not in existing_titles:
                db.add(
                    Notification(
                        user_id=user.id,
                        notification_type="deadline_approaching",
                        title=title,
                        message=f"Closes on {sch.last_date} ({days_left} days left). Complete your documents and submit on time.",
                        is_read=False,
                    )
                )
                existing_titles.add(title)
    db.commit()


@router.get("")
def list_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _sync_deadline_reminders(current_user, db)
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .all()
    )
    return {
        "items": [
            {
                "id": n.id,
                "notification_type": n.notification_type,
                "title": n.title,
                "message": n.message,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in rows
        ]
    }


@router.post("/{notif_id}/read")
def mark_read(
    notif_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = (
        db.query(Notification)
        .filter(Notification.id == notif_id, Notification.user_id == current_user.id)
        .first()
    )
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found.")
    n.is_read = True
    db.commit()
    return {"ok": True}


@router.post("/read-all")
def mark_all_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id, Notification.is_read == False)  # noqa: E712
        .update({"is_read": True})
    )
    db.commit()
    return {"ok": True}
