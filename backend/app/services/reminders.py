from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models import Application, Reminder


def sync_reminders(db: Session, app: Application) -> None:
    if app.interview_at:
        _ensure(db, app, f"面试提醒：{app.company} · {app.position}", app.interview_at - timedelta(hours=2))
    if app.next_follow_up:
        _ensure(db, app, f"跟进提醒：{app.company} · {app.position}", app.next_follow_up)
    if app.status == "applied" and app.applied_at:
        _ensure(db, app, f"投递后跟进：{app.company}", app.applied_at + timedelta(days=7))


def _ensure(db: Session, app: Application, title: str, remind_at: datetime) -> None:
    exists = (
        db.query(Reminder)
        .filter(
            Reminder.application_id == app.id,
            Reminder.title == title,
            Reminder.is_done.is_(False),
        )
        .first()
    )
    if exists:
        exists.remind_at = remind_at
        return
    db.add(Reminder(user_id=app.user_id, application_id=app.id, title=title, remind_at=remind_at))
