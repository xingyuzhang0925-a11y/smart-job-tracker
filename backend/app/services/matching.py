from app.services.llm import chat_text
from app.services.skills import extract_skills


def match_resume_jd(resume_text: str, resume_skills: list[str], jd_text: str, jd_skills: list[str]) -> dict:
    r_skills = set(resume_skills or extract_skills(resume_text))
    j_skills = set(jd_skills or extract_skills(jd_text))
    if not j_skills and not r_skills:
        score = 40.0
        hit, miss = [], []
    else:
        hit = sorted(r_skills & j_skills)
        miss = sorted(j_skills - r_skills)
        cover = len(hit) / len(j_skills) if j_skills else 0.5
        extra = min(len(r_skills) / 12, 1)
        text_hit = sum(1 for s in j_skills if s.lower() in resume_text.lower())
        text_ratio = text_hit / len(j_skills) if j_skills else 0
        score = round(min(100.0, 55 * cover + 20 * extra + 25 * text_ratio), 1)

    suggestions = []
    for skill in miss[:6]:
        suggestions.append(f"补充与「{skill}」相关的项目经历或关键词")
    if score < 60:
        suggestions.append("当前匹配偏低，建议换一份更贴近该方向的简历，或调整投递目标")
    if not suggestions:
        suggestions.append("技能覆盖较好，可在自我介绍中强调已匹配项目成果")

    reason_fallback = (
        f"匹配分 {score}。已覆盖技能：{'、'.join(hit) or '暂无'}。"
        f"{'缺失：' + '、'.join(miss) if miss else '岗位核心技能基本覆盖。'}"
    )
    reason = chat_text(
        "你是求职顾问，用不超过 80 字解释人岗匹配结果，不要列条目。",
        f"简历技能:{list(r_skills)}\nJD技能:{list(j_skills)}\n分数:{score}",
        reason_fallback,
    )
    return {
        "score": score,
        "matched_skills": hit,
        "missing_skills": miss,
        "suggestions": suggestions,
        "reason": reason,
    }
