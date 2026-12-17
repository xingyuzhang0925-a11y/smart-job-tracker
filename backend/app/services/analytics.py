from collections import defaultdict
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.constants import INTERVIEW_STATUSES, STATUS_LABELS
from app.models import Application, ApplicationEvent


def _in_range(items: list[Application], start: datetime | None, end: datetime | None) -> list[Application]:
    result = []
    for item in items:
        ts = item.applied_at or item.created_at
        if start and ts < start:
            continue
        if end and ts > end:
            continue
        result.append(item)
    return result


def build_analytics(db: Session, user_id: int, start: datetime | None, end: datetime | None) -> dict:
    apps = db.query(Application).filter(Application.user_id == user_id).all()
    scoped = _in_range(apps, start, end)
    now = datetime.utcnow()
    week_ago = now - timedelta(days=7)

    total = len(scoped)
    interviewing = sum(1 for a in scoped if a.status in INTERVIEW_STATUSES)
    offers = [a for a in scoped if a.status in {"offer", "accepted"}]
    applied_week = sum(1 for a in scoped if (a.applied_at or a.created_at) >= week_ago)
    overdue = [
        a
        for a in scoped
        if a.next_follow_up and a.next_follow_up < now and a.status not in {"accepted", "rejected", "closed", "offer"}
    ]
    today_interviews = [
        a
        for a in apps
        if a.interview_at and a.interview_at.date() == now.date()
    ]

    interviewed_ids = {
        ev.application_id
        for ev in db.query(ApplicationEvent)
        .join(Application)
        .filter(Application.user_id == user_id, ApplicationEvent.to_status.in_(INTERVIEW_STATUSES))
    }

    def reached_interview(a: Application) -> bool:
        return a.status in INTERVIEW_STATUSES or a.status in {"offer", "accepted"} or a.id in interviewed_ids
    
    applied_n = sum(1 for a in scoped if a.status != "wishlist")
    contacted_n = sum(1 for a in scoped if a.status not in {"wishlist", "applied"})
    interview_n = sum(1 for a in scoped if reached_interview(a))
    offer_n = len(offers)
    funnel = [
        {"key": "applied", "label": "投递", "value": applied_n},
        {"key": "contacted", "label": "沟通", "value": contacted_n},
        {"key": "interview", "label": "面试", "value": interview_n},
        {"key": "offer", "label": "Offer", "value": offer_n},
    ]

    def group_count(field: str) -> list[dict]:
        counter: dict[str, int] = defaultdict(int)
        conv: dict[str, int] = defaultdict(int)
        for a in scoped:
            if a.status == "wishlist":
                continue
            key = getattr(a, field) or "未填写"
            counter[key] += 1
            if reached_interview(a):
                conv[key] += 1
        rows = []
        for key, value in sorted(counter.items(), key=lambda x: -x[1]):
            rows.append({
                "name": key,
                "count": value,
                "interview": conv[key],
                "rate": round(conv[key] / value * 100, 1) if value else 0,
            })
        return rows

    events = (
        db.query(ApplicationEvent)
        .join(Application)
        .filter(Application.user_id == user_id, ApplicationEvent.type == "status")
        .all()
    )
    first_response: list[float] = []
    process_days: list[float] = []
    rounds: list[int] = []
    by_app_events: dict[int, list[ApplicationEvent]] = defaultdict(list)
    for ev in events:
        by_app_events[ev.application_id].append(ev)
    for app_id, evs in by_app_events.items():
        evs.sort(key=lambda x: x.event_at)
        if len(evs) >= 2:
            first_response.append((evs[1].event_at - evs[0].event_at).total_seconds() / 86400)
        process_days.append((evs[-1].event_at - evs[0].event_at).total_seconds() / 86400)
        rounds.append(sum(1 for e in evs if e.to_status in INTERVIEW_STATUSES))

    salary_expect = [((a.salary_min or 0) + (a.salary_max or 0)) / 2 for a in scoped if a.salary_min or a.salary_max]
    salary_offers = [a.salary_offer for a in scoped if a.salary_offer]

    status_counts = defaultdict(int)
    for a in scoped:
        status_counts[a.status] += 1
    bottleneck = max(status_counts.items(), key=lambda x: x[1])[0] if status_counts else ""

    trend_days = 30
    trend = []
    for i in range(trend_days - 1, -1, -1):
        day = (now - timedelta(days=i)).date()
        apply_c = sum(1 for a in apps if (a.applied_at or a.created_at).date() == day)
        iv_c = sum(1 for a in apps if a.interview_at and a.interview_at.date() == day)
        trend.append({"date": day.isoformat(), "applied": apply_c, "interview": iv_c})

    return {
        "summary": {
            "total": total,
            "active": sum(1 for a in scoped if a.status not in {"accepted", "rejected", "closed"}),
            "interviewing": interviewing,
            "offers": offer_n,
            "applied_week": applied_week,
            "overdue": len(overdue),
            "today_interviews": len(today_interviews),
        },
        "funnel": funnel,
        "by_source": group_count("source"),
        "by_city": group_count("city"),
        "by_industry": group_count("industry"),
        "by_job_type": group_count("job_type"),
        "timing": {
            "avg_response_days": round(sum(first_response) / len(first_response), 1) if first_response else 0,
            "avg_process_days": round(sum(process_days) / len(process_days), 1) if process_days else 0,
            "avg_rounds": round(sum(rounds) / len(rounds), 1) if rounds else 0,
        },
        "salary": {
            "expect_avg": round(sum(salary_expect) / len(salary_expect), 0) if salary_expect else 0,
            "offer_avg": round(sum(salary_offers) / len(salary_offers), 0) if salary_offers else 0,
            "offers": salary_offers,
        },
        "status_counts": [
            {"key": k, "label": STATUS_LABELS.get(k, k), "value": v}
            for k, v in sorted(status_counts.items(), key=lambda x: -x[1])
        ],
        "bottleneck": STATUS_LABELS.get(bottleneck, bottleneck),
        "trend": trend,
    }
