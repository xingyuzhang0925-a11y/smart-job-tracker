from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps import get_current_user
from app.models import Resume, User
from app.schemas import ResumeCreate, ResumeOut, ResumeUpdate
from app.services.skills import as_json_list, dump_skills, extract_skills

router = APIRouter(prefix="/api/resumes", tags=["resumes"])


def to_out(item: Resume) -> ResumeOut:
    data = ResumeOut.model_validate(item)
    data.skills = as_json_list(item.skills)
    return data


@router.get("", response_model=list[ResumeOut])
def list_resumes(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    items = db.query(Resume).filter(Resume.user_id == user.id).order_by(Resume.is_default.desc(), Resume.id.desc()).all()
    return [to_out(x) for x in items]


@router.post("", response_model=ResumeOut)
def create_resume(body: ResumeCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if body.is_default:
        db.query(Resume).filter(Resume.user_id == user.id).update({"is_default": False})
    item = Resume(
        user_id=user.id,
        name=body.name,
        version_tag=body.version_tag,
        content_text=body.content_text,
        skills=dump_skills(extract_skills(body.content_text)),
        is_default=body.is_default,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return to_out(item)


@router.post("/upload", response_model=ResumeOut)
def upload_resume(
    name: str = "简历",
    version_tag: str = "通用",
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    suffix = Path(file.filename or "").suffix.lower()
    raw = file.file.read()
    dest = settings.upload_path / f"u{user.id}_{file.filename}"
    dest.write_bytes(raw)
    text = ""
    if suffix == ".pdf":
        reader = PdfReader(dest)
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    else:
        text = raw.decode("utf-8", errors="ignore")
    item = Resume(
        user_id=user.id,
        name=name,
        version_tag=version_tag,
        content_text=text,
        file_path=str(dest),
        skills=dump_skills(extract_skills(text)),
        is_default=False,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return to_out(item)


@router.put("/{resume_id}", response_model=ResumeOut)
def update_resume(resume_id: int, body: ResumeUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = _get(db, user.id, resume_id)
    data = body.model_dump(exclude_unset=True)
    if data.get("is_default"):
        db.query(Resume).filter(Resume.user_id == user.id).update({"is_default": False})
    if "content_text" in data:
        data["skills"] = dump_skills(extract_skills(data["content_text"] or ""))
    for field, value in data.items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return to_out(item)


@router.delete("/{resume_id}")
def delete_resume(resume_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = _get(db, user.id, resume_id)
    db.delete(item)
    db.commit()
    return {"ok": True}


def _get(db: Session, user_id: int, resume_id: int) -> Resume:
    item = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user_id).first()
    if not item:
        raise HTTPException(404, "简历不存在")
    return item
