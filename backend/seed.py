from datetime import datetime, timedelta

from app.auth_utils import hash_password
from app.database import SessionLocal
from app.db_wait import wait_for_db
from app.models import Application, ApplicationEvent, Reminder, Resume, User
from app.services.skills import dump_skills

wait_for_db()


def run():
    db = SessionLocal()
    if db.query(User).filter(User.username == "demo").first():
        print("demo user exists")
        db.close()
        return

    user = User(
        username="demo",
        email="demo@jobtrack.local",
        hashed_password=hash_password("demo1234"),
        display_name="演示用户",
        target_role="前端开发工程师",
        target_city="杭州",
        expected_salary=22000,
    )
    db.add(user)
    db.flush()

    resume_fe = Resume(
        user_id=user.id,
        name="前端方向简历",
        version_tag="前端",
        is_default=True,
        content_text="熟悉 React、TypeScript、Vite、Ant Design、ECharts，有数据可视化与后台系统经验。掌握 HTML/CSS、Webpack、Git、Nginx。",
        skills=dump_skills(["React", "TypeScript", "Vite", "Ant Design", "ECharts", "HTML", "CSS", "Git", "Nginx"]),
    )
    resume_full = Resume(
        user_id=user.id,
        name="全栈方向简历",
        version_tag="全栈",
        content_text="熟悉 React 与 FastAPI，使用 PostgreSQL、Redis、Docker 部署。了解 Python 数据分析与 LLM 应用集成。",
        skills=dump_skills(["React", "FastAPI", "Python", "PostgreSQL", "Redis", "Docker", "数据分析"]),
    )
    db.add_all([resume_fe, resume_full])
    db.flush()

    now = datetime.utcnow()
    samples = [
        ("字节跳动", "前端开发工程师", "杭州", "BOSS直聘", "互联网", "applied", 20000, 30000, None, 3, 12),
        ("阿里巴巴", "前端开发工程师", "杭州", "内推", "互联网", "interview_2", 25000, 35000, None, 5, 25),
        ("网易", "Web 前端", "杭州", "官网", "互联网", "interview_1", 18000, 28000, None, 4, 18),
        ("美团", "前端开发", "北京", "智联招聘", "互联网", "contacted", 20000, 30000, None, 3, 9),
        ("腾讯", "前端开发工程师", "深圳", "BOSS直聘", "互联网", "written", 22000, 35000, None, 4, 16),
        ("蚂蚁集团", "体验技术", "杭州", "内推", "金融科技", "offer", 28000, 40000, 32000, 5, 30),
        ("华为", "前端开发", "杭州", "官网", "通信", "applied", 18000, 26000, None, 2, 6),
        ("小红书", "前端开发", "上海", "拉勾", "互联网", "rejected", 22000, 32000, None, 3, 20),
        ("拼多多", "前端开发", "上海", "BOSS直聘", "电商", "closed", 25000, 40000, None, 2, 22),
        ("得物", "前端开发", "上海", "猎聘", "电商", "wishlist", 18000, 28000, None, 3, 0),
        ("商汤科技", "前端开发", "上海", "智联招聘", "人工智能", "applied", 18000, 26000, None, 2, 8),
        ("深信服", "前端开发", "深圳", "前程无忧", "网络安全", "contacted", 16000, 24000, None, 3, 11),
        ("中大型银行科技", "前端开发", "杭州", "官网", "金融", "interview_final", 20000, 28000, None, 4, 28),
        ("创业公司A", "全栈工程师", "远程", "海投网", "企业服务", "applied", 15000, 22000, None, 2, 5),
        ("创业公司B", "React 开发", "杭州", "BOSS直聘", "企业服务", "wishlist", 16000, 24000, None, 3, 0),
    ]

    for i, (company, position, city, source, industry, status, smin, smax, soffer, pri, days) in enumerate(samples):
        applied = now - timedelta(days=days) if days else None
        interview = now + timedelta(days=1, hours=i) if status.startswith("interview") or status == "written" else None
        follow = now - timedelta(days=1) if status == "applied" and i % 2 == 0 else (now + timedelta(days=3) if status == "applied" else None)
        jd = f"{company}招聘{position}，工作地点{city}。要求 React、TypeScript、熟悉前端工程化，薪资{smin//1000}k-{smax//1000}k。"
        app = Application(
            user_id=user.id,
            resume_id=resume_fe.id,
            company=company,
            position=position,
            city=city,
            source=source,
            industry=industry,
            job_type="全职",
            salary_min=smin,
            salary_max=smax,
            salary_offer=soffer,
            status=status,
            jd_text=jd,
            skills=dump_skills(["React", "TypeScript"]),
            match_score=round(60 + (i * 2.3) % 30, 1),
            match_detail="演示数据自动匹配",
            priority=pri,
            notes="演示数据",
            applied_at=applied,
            next_follow_up=follow,
            interview_at=interview,
        )
        db.add(app)
        db.flush()
        start = applied or now - timedelta(days=2)
        db.add(ApplicationEvent(application_id=app.id, type="status", to_status="wishlist", content="加入想投", event_at=start))
        if status != "wishlist":
            db.add(ApplicationEvent(application_id=app.id, type="status", from_status="wishlist", to_status="applied", content="已投递", event_at=applied or start))
        if status not in {"wishlist", "applied"}:
            db.add(ApplicationEvent(application_id=app.id, type="status", from_status="applied", to_status=status, content="状态推进", event_at=now - timedelta(days=max(days // 3, 1))))
        if interview:
            db.add(Reminder(user_id=user.id, application_id=app.id, title=f"面试提醒：{company} · {position}", remind_at=interview))
        if follow:
            db.add(Reminder(user_id=user.id, application_id=app.id, title=f"跟进提醒：{company}", remind_at=follow, is_done=False))

    db.commit()
    db.close()
    print("seeded demo / demo1234")


if __name__ == "__main__":
    run()
