import json

from sqlalchemy.orm import Session

from app.constants import INTERVIEW_STATUSES
from app.models import Application
from app.services.analytics import build_analytics
from app.services.llm import chat_text


def build_insights(db: Session, user_id: int) -> dict:
    data = build_analytics(db, user_id, None, None)
    apps = db.query(Application).filter(Application.user_id == user_id).all()
    items: list[str] = []

    sources = data.get("by_source") or []
    if len(sources) >= 2:
        top, second = sources[0], sources[1]
        if top["rate"] > second["rate"] + 5:
            items.append(
                f"{top['name']} 的面试转化率 {top['rate']}%，高于 {second['name']} 的 {second['rate']}%，建议加大该渠道投入。"
            )

    if data["bottleneck"]:
        items.append(f"当前最多记录停在「{data['bottleneck']}」，优先处理这一阶段的跟进。")

    by_industry = {}
    for a in apps:
        key = a.industry or a.position or "未分类"
        by_industry.setdefault(key, {"n": 0, "iv": 0})
        by_industry[key]["n"] += 1
        if a.status in INTERVIEW_STATUSES or a.status in {"offer", "accepted"}:
            by_industry[key]["iv"] += 1
    for name, stat in by_industry.items():
        if stat["n"] >= 5 and stat["iv"] == 0:
            items.append(f"「{name}」已投 {stat['n']} 份但尚无面试，建议改简历关键词或调整方向。")

    overdue = data["summary"]["overdue"]
    if overdue:
        items.append(f"有 {overdue} 条跟进已逾期，建议今天先完成追问。")

    if data["summary"]["offers"]:
        items.append(f"已拿到 {data['summary']['offers']} 个 Offer，可对比薪资与城市后再决定。")

    if not items:
        items.append("投递数据还不多。先录入 10 条以上申请，洞察会更准。")

    polished = chat_text(
        "你是求职数据分析顾问，把要点改写成 3 到 5 条简洁中文建议，每条一行，不要标题。",
        json.dumps(items, ensure_ascii=False),
        "\n".join(items),
    )
    lines = [x.strip(" -•") for x in polished.splitlines() if x.strip()]
    return {"items": lines or items, "raw": items}
