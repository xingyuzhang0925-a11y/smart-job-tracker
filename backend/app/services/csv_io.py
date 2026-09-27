import io
from datetime import datetime

import pandas as pd
from sqlalchemy.orm import Session

from app.constants import STATUS_LABELS, STATUS_ORDER
from app.models import Application, ApplicationEvent
from app.services.skills import dump_skills


REVERSE_STATUS = {v: k for k, v in STATUS_LABELS.items()}
COLUMNS = [
    "company",
    "position",
    "city",
    "source",
    "industry",
    "job_type",
    "salary_min",
    "salary_max",
    "salary_offer",
    "status",
    "jd_url",
    "notes",
    "applied_at",
]


def export_apps(apps: list[Application], fmt: str = "csv") -> tuple[bytes, str, str]:
    rows = []
    for a in apps:
        rows.append({
            "company": a.company,
            "position": a.position,
            "city": a.city,
            "source": a.source,
            "industry": a.industry,
            "job_type": a.job_type,
            "salary_min": a.salary_min,
            "salary_max": a.salary_max,
            "salary_offer": a.salary_offer,
            "status": STATUS_LABELS.get(a.status, a.status),
            "jd_url": a.jd_url,
            "notes": a.notes,
            "applied_at": a.applied_at.isoformat() if a.applied_at else "",
        })
    df = pd.DataFrame(rows, columns=COLUMNS)
    if fmt == "xlsx":
        buf = io.BytesIO()
        df.to_excel(buf, index=False)
        return buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "applications.xlsx"
    text = df.to_csv(index=False)
    return text.encode("utf-8-sig"), "text/csv", "applications.csv"


def import_apps(db: Session, user_id: int, content: bytes, filename: str) -> int:
    buf = io.BytesIO(content)
    if filename.endswith(".xlsx") or filename.endswith(".xls"):
        df = pd.read_excel(buf)
    else:
        df = pd.read_csv(buf)
    df.columns = [str(c).strip() for c in df.columns]
    mapping = {
        "公司": "company",
        "岗位": "position",
        "城市": "city",
        "渠道": "source",
        "行业": "industry",
        "类型": "job_type",
        "状态": "status",
        "备注": "notes",
        "投递时间": "applied_at",
    }
    df = df.rename(columns=mapping)
    count = 0
    for _, row in df.iterrows():
        company = str(row.get("company") or "").strip()
        position = str(row.get("position") or "").strip()
        if not company or not position or company == "nan":
            continue
        status_raw = str(row.get("status") or "wishlist")
        status = REVERSE_STATUS.get(status_raw, status_raw if status_raw in STATUS_ORDER else "applied")
        applied_at = _parse_dt(row.get("applied_at"))
        app = Application(
            user_id=user_id,
            company=company,
            position=position,
            city=str(row.get("city") or "") if not _nan(row.get("city")) else "",
            source=str(row.get("source") or "其他") if not _nan(row.get("source")) else "其他",
            industry=str(row.get("industry") or "") if not _nan(row.get("industry")) else "",
            job_type=str(row.get("job_type") or "全职") if not _nan(row.get("job_type")) else "全职",
            salary_min=_to_int(row.get("salary_min")),
            salary_max=_to_int(row.get("salary_max")),
            salary_offer=_to_int(row.get("salary_offer")),
            status=status,
            jd_url=str(row.get("jd_url") or "") if not _nan(row.get("jd_url")) else "",
            notes=str(row.get("notes") or "") if not _nan(row.get("notes")) else "",
            applied_at=applied_at,
            skills=dump_skills([]),
        )
        db.add(app)
        db.flush()
        db.add(ApplicationEvent(
            application_id=app.id,
            type="status",
            to_status=status,
            content="表格导入",
            event_at=applied_at or datetime.utcnow(),
        ))
        count += 1
    db.commit()
    return count


def _nan(value) -> bool:
    return value is None or (isinstance(value, float) and pd.isna(value)) or str(value) == "nan"


def _to_int(value) -> int | None:
    if _nan(value):
        return None
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def _parse_dt(value) -> datetime | None:
    if _nan(value) or value == "":
        return None
    if isinstance(value, datetime):
        return value
    text = str(value)
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(text[:19], fmt)
        except ValueError:
            continue
    return None
