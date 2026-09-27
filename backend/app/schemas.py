import json
from datetime import datetime

from pydantic import BaseModel, Field, field_validator


def _skills(v):
    if isinstance(v, list):
        return [str(x) for x in v]
    if not v:
        return []
    try:
        data = json.loads(v)
        return [str(x) for x in data] if isinstance(data, list) else []
    except json.JSONDecodeError:
        return []


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    username: str = Field(min_length=2, max_length=64)
    email: str
    password: str = Field(min_length=6, max_length=64)
    display_name: str = ""


class UserLogin(BaseModel):
    username: str
    password: str


class UserUpdate(BaseModel):
    display_name: str | None = None
    email: str | None = None
    target_role: str | None = None
    target_city: str | None = None
    expected_salary: int | None = None


class PasswordChange(BaseModel):
    old_password: str
    new_password: str = Field(min_length=6, max_length=64)


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    display_name: str
    target_role: str
    target_city: str
    expected_salary: int | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ResumeCreate(BaseModel):
    name: str
    version_tag: str = "通用"
    content_text: str = ""
    is_default: bool = False


class ResumeUpdate(BaseModel):
    name: str | None = None
    version_tag: str | None = None
    content_text: str | None = None
    is_default: bool | None = None


class ResumeOut(BaseModel):
    id: int
    name: str
    version_tag: str
    content_text: str
    file_path: str
    skills: list[str]
    is_default: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

    @field_validator("skills", mode="before")
    @classmethod
    def _parse_skills(cls, v):
        return _skills(v)


class ApplicationCreate(BaseModel):
    company: str
    position: str
    city: str = ""
    source: str = "其他"
    industry: str = ""
    job_type: str = "全职"
    salary_min: int | None = None
    salary_max: int | None = None
    salary_offer: int | None = None
    status: str = "wishlist"
    jd_text: str = ""
    jd_url: str = ""
    skills: list[str] = []
    resume_id: int | None = None
    priority: int = 3
    notes: str = ""
    applied_at: datetime | None = None
    next_follow_up: datetime | None = None
    interview_at: datetime | None = None


class ApplicationUpdate(BaseModel):
    company: str | None = None
    position: str | None = None
    city: str | None = None
    source: str | None = None
    industry: str | None = None
    job_type: str | None = None
    salary_min: int | None = None
    salary_max: int | None = None
    salary_offer: int | None = None
    status: str | None = None
    jd_text: str | None = None
    jd_url: str | None = None
    skills: list[str] | None = None
    resume_id: int | None = None
    priority: int | None = None
    notes: str | None = None
    applied_at: datetime | None = None
    next_follow_up: datetime | None = None
    interview_at: datetime | None = None
    match_score: float | None = None
    match_detail: str | None = None


class EventCreate(BaseModel):
    type: str = "note"
    content: str = ""
    event_at: datetime | None = None


class EventOut(BaseModel):
    id: int
    type: str
    from_status: str
    to_status: str
    content: str
    event_at: datetime

    model_config = {"from_attributes": True}


class ApplicationOut(BaseModel):
    id: int
    resume_id: int | None
    company: str
    position: str
    city: str
    source: str
    industry: str
    job_type: str
    salary_min: int | None
    salary_max: int | None
    salary_offer: int | None
    status: str
    jd_text: str
    jd_url: str
    skills: list[str]
    match_score: float | None
    match_detail: str
    priority: int
    notes: str
    applied_at: datetime | None
    next_follow_up: datetime | None
    interview_at: datetime | None
    created_at: datetime
    updated_at: datetime
    events: list[EventOut] = []

    model_config = {"from_attributes": True}

    @field_validator("skills", mode="before")
    @classmethod
    def _parse_skills(cls, v):
        return _skills(v)


class ReminderCreate(BaseModel):
    application_id: int | None = None
    title: str
    remind_at: datetime


class ReminderOut(BaseModel):
    id: int
    application_id: int | None
    title: str
    remind_at: datetime
    is_done: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class JDParseIn(BaseModel):
    text: str
    create: bool = False
    resume_id: int | None = None


class MatchIn(BaseModel):
    application_id: int | None = None
    resume_id: int | None = None
    jd_text: str = ""


class CompareIn(BaseModel):
    jd_text: str
    resume_ids: list[int]


class MessageIn(BaseModel):
    application_id: int
    kind: str = "followup"


class QuestionsIn(BaseModel):
    application_id: int | None = None
    jd_text: str = ""


class ReviewIn(BaseModel):
    application_id: int
    notes: str = ""
