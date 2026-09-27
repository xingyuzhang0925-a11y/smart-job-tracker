from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Application, Reminder, User
from app.schemas import ReminderCreate, ReminderOut

router = APIRouter(prefix="/api/reminders", tags=["reminders"])


@router.get("", response_model=list[ReminderOut])
def list_reminders(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return (
        db.query(Reminder)
        .filter(Reminder.user_id == user.id)
        .order_by(Reminder.is_done, Reminder.remind_at)
        .all()
    )


@router.get("/todos")
def todos(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    now = datetime.utcnow()
    soon = now + timedelta(days=2)
    reminders = db.query(Reminder).filter(Reminder.user_id == user.id, Reminder.is_done.is_(False)).all()
    apps = db.query(Application).filter(Application.user_id == user.id).all()
    return {
        "today_interviews": [
            {"id": a.id, "company": a.company, "position": a.position, "interview_at": a.interview_at}
            for a in apps
            if a.interview_at and a.interview_at.date() == now.date()
        ],
        "overdue": [r for r in reminders if r.remind_at < now],
        "upcoming": [r for r in reminders if now <= r.remind_at <= soon],
        "calendar": [
            {
                "id": a.id,
                "company": a.company,
                "position": a.position,
                "status": a.status,
                "interview_at": a.interview_at,
                "next_follow_up": a.next_follow_up,
            }
            for a in apps
            if a.interview_at or a.next_follow_up
        ],
    }


@router.post("", response_model=ReminderOut)
def create_reminder(body: ReminderCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = Reminder(
        user_id=user.id,
        application_id=body.application_id,
        title=body.title,
        remind_at=body.remind_at,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.post("/{reminder_id}/done")
def done(reminder_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = db.query(Reminder).filter(Reminder.id == reminder_id, Reminder.user_id == user.id).first()
    if not item:
        raise HTTPException(404, "提醒不存在")
    item.is_done = True
    db.commit()
    return {"ok": True}
