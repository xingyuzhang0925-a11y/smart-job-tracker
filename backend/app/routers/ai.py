from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.constants import STATUS_LABELS
from app.database import get_db
from app.deps import get_current_user
from app.models import Application, ApplicationEvent, Resume, User
from app.schemas import CompareIn, JDParseIn, MatchIn, MessageIn, QuestionsIn, ReviewIn
from app.services.jd_parse import parse_invite, parse_jd
from app.services.llm import chat_text, llm_enabled
from app.services.matching import match_resume_jd
from app.services.reminders import sync_reminders
from app.services.skills import as_json_list, dump_skills

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.get("/status")
def status():
    return {"llm_enabled": llm_enabled()}


@router.post("/parse-jd")
def parse_jd_api(body: JDParseIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    parsed = parse_jd(body.text)
    created = None
    if body.create and parsed.get("company") and parsed.get("position"):
        app = Application(
            user_id=user.id,
            resume_id=body.resume_id,
            company=parsed.get("company") or "未知公司",
            position=parsed.get("position") or "未知岗位",
            city=parsed.get("city") or "",
            source=parsed.get("source") or "其他",
            industry=parsed.get("industry") or "",
            job_type=parsed.get("job_type") or "全职",
            salary_min=parsed.get("salary_min"),
            salary_max=parsed.get("salary_max"),
            status="wishlist",
            jd_text=body.text,
            skills=dump_skills(parsed.get("skills") or []),
        )
        db.add(app)
        db.flush()
        db.add(ApplicationEvent(application_id=app.id, type="status", to_status="wishlist", content="JD 解析创建"))
        db.commit()
        created = app.id
    return {"parsed": parsed, "created_id": created}


@router.post("/parse-invite")
def parse_invite_api(body: JDParseIn):
    return parse_invite(body.text)


@router.post("/match")
def match_api(body: MatchIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    resume_text, resume_skills, jd_text, jd_skills = "", [], body.jd_text, []
    app = None
    if body.application_id:
        app = db.query(Application).filter(Application.id == body.application_id, Application.user_id == user.id).first()
        if not app:
            raise HTTPException(404, "申请不存在")
        jd_text = jd_text or app.jd_text
        jd_skills = as_json_list(app.skills)
        if not body.resume_id:
            body.resume_id = app.resume_id
    resume = None
    if body.resume_id:
        resume = db.query(Resume).filter(Resume.id == body.resume_id, Resume.user_id == user.id).first()
    if not resume:
        resume = db.query(Resume).filter(Resume.user_id == user.id, Resume.is_default.is_(True)).first()
    if not resume:
        raise HTTPException(400, "请先创建简历")
    resume_text, resume_skills = resume.content_text, as_json_list(resume.skills)
    result = match_resume_jd(resume_text, resume_skills, jd_text, jd_skills)
    if app:
        app.match_score = result["score"]
        app.match_detail = result["reason"]
        if body.resume_id:
            app.resume_id = body.resume_id
        db.commit()
    return result


@router.post("/compare")
def compare(body: CompareIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = []
    for rid in body.resume_ids:
        resume = db.query(Resume).filter(Resume.id == rid, Resume.user_id == user.id).first()
        if not resume:
            continue
        result = match_resume_jd(resume.content_text, as_json_list(resume.skills), body.jd_text, [])
        rows.append({"resume_id": resume.id, "name": resume.name, "version_tag": resume.version_tag, **result})
    rows.sort(key=lambda x: x["score"], reverse=True)
    return {"items": rows}


@router.post("/message")
def message(body: MessageIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    app = _app(db, user.id, body.application_id)
    templates = {
        "greeting": f"您好，我是应聘{app.position}的候选人，对{app.company}的这个方向很感兴趣，方便沟通一下岗位要求吗？",
        "followup": f"您好，我于日前投递了{app.company}的{app.position}，想请教一下目前进展，如需补充材料我可以马上提供。",
        "thanks": f"感谢今天的面试交流，我对{app.company}的{app.position}更加明确了。如需补充作品或项目说明，我随时可以发送。",
        "reject": f"感谢贵司的认可。综合职业规划，我暂时无法接受该 Offer，祝{app.company}招到更合适的同事。",
    }
    fallback = templates.get(body.kind, templates["followup"])
    text = chat_text(
        "你是求职沟通助手，写一封简短、礼貌、可直接发送的中文消息，不超过 120 字。",
        f"类型:{body.kind}\n公司:{app.company}\n岗位:{app.position}\n状态:{STATUS_LABELS.get(app.status, app.status)}",
        fallback,
    )
    return {"kind": body.kind, "text": text}


@router.post("/questions")
def questions(body: QuestionsIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    jd = body.jd_text
    company, position = "", ""
    if body.application_id:
        app = _app(db, user.id, body.application_id)
        jd = jd or app.jd_text
        company, position = app.company, app.position
    fallback = "\n".join([
        "1. 请做一分钟自我介绍，并说明为什么适合这个岗位。",
        "2. 讲一个你独立负责的项目：背景、方案、结果与复盘。",
        "3. 如何排查线上性能问题？请按步骤说明。",
        "4. 你与产品/同事意见不一致时怎么推进？",
        "5. 未来一年你希望在这个岗位上做成哪三件事？",
    ])
    text = chat_text(
        "根据 JD 生成 8 道中文面试题，覆盖基础、项目、场景题，只输出题目列表。",
        f"公司:{company}\n岗位:{position}\nJD:{jd[:2500]}",
        fallback,
    )
    items = [x.lstrip("0123456789.-、 ") for x in text.splitlines() if x.strip()]
    return {"items": items}


@router.post("/review")
def review(body: ReviewIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    app = _app(db, user.id, body.application_id)
    fallback = (
        f"# {app.company} · {app.position} 面试复盘\n"
        f"- 日期：{datetime.utcnow().date()}\n"
        "- 面试官与轮次：\n- 被问到的题目：\n- 我答得好的点：\n- 答得不好的点：\n"
        "- 需要补的知识：\n- 下次行动：\n"
        f"{body.notes}"
    )
    text = chat_text(
        "生成一份简洁的中文面试复盘 Markdown，包含题目、优缺点和下次行动。",
        f"公司:{app.company}\n岗位:{app.position}\n备注:{body.notes}",
        fallback,
    )
    db.add(ApplicationEvent(application_id=app.id, type="review", content=text))
    db.commit()
    return {"text": text}


def _app(db: Session, user_id: int, app_id: int) -> Application:
    app = db.query(Application).filter(Application.id == app_id, Application.user_id == user_id).first()
    if not app:
        raise HTTPException(404, "申请不存在")
    return app
