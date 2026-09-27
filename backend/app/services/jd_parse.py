import re

from app.services.llm import chat_json
from app.services.skills import extract_skills, parse_city, parse_salary, parse_years


def parse_jd(text: str) -> dict:
    salary_min, salary_max = parse_salary(text)
    city = parse_city(text)
    years = parse_years(text)
    skills = extract_skills(text)
    company = ""
    position = ""
    company_match = re.search(r"(?:公司|企业)[：:]\s*([^\n]{2,30})", text)
    if company_match:
        company = company_match.group(1).strip()
    pos_match = re.search(r"(?:职位|岗位|招聘)[：:]\s*([^\n]{2,30})", text)
    if pos_match:
        position = pos_match.group(1).strip()
    if not position:
        first = text.strip().splitlines()[0].strip() if text.strip() else ""
        if 2 <= len(first) <= 30:
            position = first
    duties = [line.strip(" -•\t") for line in text.splitlines() if "负责" in line or "参与" in line][:6]

    fallback = {
        "company": company,
        "position": position,
        "city": city,
        "salary_min": salary_min,
        "salary_max": salary_max,
        "years": years,
        "skills": skills,
        "duties": duties,
        "source": "其他",
        "industry": "",
        "job_type": "全职",
        "used_llm": False,
    }
    data = chat_json(
        "你是求职助手，从招聘 JD 中抽取结构化字段。",
        text[:4000],
        fallback,
    )
    result = {**fallback, **{k: v for k, v in data.items() if v not in (None, "", [])}}
    if not result.get("skills"):
        result["skills"] = skills
    if not result.get("salary_min"):
        result["salary_min"] = salary_min
        result["salary_max"] = salary_max
    result["used_llm"] = result != fallback and bool(data.get("position") or data.get("company"))
    return result


def parse_invite(text: str) -> dict:
    parsed = parse_jd(text)
    time_match = re.search(r"(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}日?\s*\d{0,2}:?\d{0,2})", text)
    parsed["interview_hint"] = time_match.group(1) if time_match else ""
    parsed["is_invite"] = any(x in text for x in ["面试", "笔试", "邀约", "请准时"])
    return parsed
