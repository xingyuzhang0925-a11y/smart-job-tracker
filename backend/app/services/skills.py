import json
import re

from app.constants import CITIES, COMMON_SKILLS


def extract_skills(text: str) -> list[str]:
    found: list[str] = []
    lower = text.lower()
    for skill in COMMON_SKILLS:
        if skill.lower() in lower or skill in text:
            found.append(skill)
    seen = set()
    result = []
    for item in found:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result


def parse_salary(text: str) -> tuple[int | None, int | None]:
    patterns = [
        r"(\d+(?:\.\d+)?)\s*[-~到至]\s*(\d+(?:\.\d+)?)\s*([kKwW万])",
        r"(\d+(?:\.\d+)?)\s*([kKwW万])\s*[-~到至]\s*(\d+(?:\.\d+)?)\s*([kKwW万])",
        r"薪资[：:]\s*(\d+)\s*[-~到至]\s*(\d+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if not match:
            continue
        groups = match.groups()
        if len(groups) == 3:
            unit = groups[2]
            factor = 1000 if unit.lower() in {"k", "w", "万"} and unit.lower() != "k" else (1000 if unit.lower() == "k" else 1)
            if unit in {"w", "W", "万"}:
                factor = 10000
            elif unit.lower() == "k":
                factor = 1000
            return int(float(groups[0]) * factor), int(float(groups[1]) * factor)
        if len(groups) == 4:
            def factor(u: str) -> int:
                return 10000 if u.lower() in {"w", "万"} else 1000
            return int(float(groups[0]) * factor(groups[1])), int(float(groups[2]) * factor(groups[3]))
        if len(groups) == 2:
            return int(float(groups[0])), int(float(groups[1]))
    return None, None


def parse_city(text: str) -> str:
    for city in CITIES:
        if city in text:
            return city
    return ""


def parse_years(text: str) -> str:
    match = re.search(r"(\d+)\s*[-~到至]?\s*(\d+)?\s*年", text)
    if match:
        return match.group(0)
    if "应届" in text:
        return "应届"
    return ""


def as_json_list(value: str | list | None) -> list[str]:
    if isinstance(value, list):
        return [str(x) for x in value]
    if not value:
        return []
    try:
        data = json.loads(value)
        if isinstance(data, list):
            return [str(x) for x in data]
    except json.JSONDecodeError:
        pass
    return []


def dump_skills(skills: list[str] | None) -> str:
    return json.dumps(skills or [], ensure_ascii=False)
