from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.constants import STATUS_LABELS
from app.database import get_db
from app.deps import get_current_user
from app.models import Application, ApplicationEvent, User
from app.schemas import ApplicationCreate, ApplicationOut, ApplicationUpdate, EventCreate, EventOut
from app.services.csv_io import export_apps, import_apps
from app.services.reminders import sync_reminders
from app.services.skills import as_json_list, dump_skills, extract_skills
from fastapi import File, UploadFile

router = APIRouter(prefix="/api/applications", tags=["applications"])


def to_out(app: Application) -> ApplicationOut:
    data = ApplicationOut.model_validate(app)
    data.skills = as_json_list(app.skills)
    return data


@router.get("", response_model=list[ApplicationOut])
def list_apps(
    q: str = "",
    status: str = "",
    city: str = "",
    source: str = "",
    company: str = "",
    sort: str = "updated",
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = db.query(Application).options(joinedload(Application.events)).filter(Application.user_id == user.id)
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Application.company.like(like), Application.position.like(like), Application.notes.like(like)))
    if status:
        query = query.filter(Application.status == status)
    if city:
        query = query.filter(Application.city == city)
    if source:
        query = query.filter(Application.source == source)
    if company:
        query = query.filter(Application.company.like(f"%{company}%"))
    if sort == "match":
        query = query.order_by(Application.match_score.desc().nullslast(), Application.updated_at.desc())
    elif sort == "applied":
        query = query.order_by(Application.applied_at.desc().nullslast())
    else:
        query = query.order_by(Application.updated_at.desc())
    return [to_out(a) for a in query.all()]


@router.post("", response_model=ApplicationOut)
def create_app(body: ApplicationCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    skills = body.skills or extract_skills(body.jd_text)
    app = Application(
        user_id=user.id,
        resume_id=body.resume_id,
        company=body.company,
        position=body.position,
        city=body.city,
        source=body.source,
        industry=body.industry,
        job_type=body.job_type,
        salary_min=body.salary_min,
        salary_max=body.salary_max,
        salary_offer=body.salary_offer,
        status=body.status,
        jd_text=body.jd_text,
        jd_url=body.jd_url,
        skills=dump_skills(skills),
        priority=body.priority,
        notes=body.notes,
        applied_at=body.applied_at or (datetime.utcnow() if body.status != "wishlist" else None),
        next_follow_up=body.next_follow_up,
        interview_at=body.interview_at,
    )
    db.add(app)
    db.flush()
    db.add(ApplicationEvent(
        application_id=app.id,
        type="status",
        to_status=app.status,
        content=f"创建申请，状态为{STATUS_LABELS.get(app.status, app.status)}",
    ))
    sync_reminders(db, app)
    db.commit()
    db.refresh(app)
    return to_out(app)


@router.get("/export")
def export_file(
    fmt: str = "csv",
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    apps = db.query(Application).filter(Application.user_id == user.id).all()
    content, media, filename = export_apps(apps, fmt)
    return Response(
        content,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/import")
def import_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    content = file.file.read()
    count = import_apps(db, user.id, content, file.filename or "data.csv")
    return {"imported": count}


@router.get("/{app_id}", response_model=ApplicationOut)
def get_app(app_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    app = _get(db, user.id, app_id)
    return to_out(app)


@router.put("/{app_id}", response_model=ApplicationOut)
def update_app(app_id: int, body: ApplicationUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    app = _get(db, user.id, app_id)
    data = body.model_dump(exclude_unset=True)
    old_status = app.status
    if "skills" in data:
        data["skills"] = dump_skills(data["skills"] or [])
    if data.get("jd_text") and "skills" not in body.model_fields_set:
        data["skills"] = dump_skills(extract_skills(data["jd_text"]))
    for field, value in data.items():
        setattr(app, field, value)
    if body.status and body.status != old_status:
        db.add(ApplicationEvent(
            application_id=app.id,
            type="status",
            from_status=old_status,
            to_status=body.status,
            content=f"{STATUS_LABELS.get(old_status, old_status)} → {STATUS_LABELS.get(body.status, body.status)}",
        ))
        if body.status == "applied" and not app.applied_at:
            app.applied_at = datetime.utcnow()
    sync_reminders(db, app)
    db.commit()
    db.refresh(app)
    return to_out(app)


@router.delete("/{app_id}")
def delete_app(app_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    app = _get(db, user.id, app_id)
    db.delete(app)
    db.commit()
    return {"ok": True}


@router.post("/{app_id}/events", response_model=EventOut)
def add_event(app_id: int, body: EventCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    app = _get(db, user.id, app_id)
    event = ApplicationEvent(
        application_id=app.id,
        type=body.type,
        content=body.content,
        event_at=body.event_at or datetime.utcnow(),
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def _get(db: Session, user_id: int, app_id: int) -> Application:
    app = (
        db.query(Application)
        .options(joinedload(Application.events))
        .filter(Application.id == app_id, Application.user_id == user_id)
        .first()
    )
    if not app:
        raise HTTPException(404, "申请不存在")
    return app
