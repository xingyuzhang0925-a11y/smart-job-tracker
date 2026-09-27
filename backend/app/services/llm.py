import json
import re

import httpx

from app.config import settings


def llm_enabled() -> bool:
    return bool(settings.llm_api_key.strip())


def chat_json(system: str, user: str, fallback: dict) -> dict:
    if not llm_enabled():
        return fallback
    try:
        payload = {
            "model": settings.llm_model,
            "messages": [
                {"role": "system", "content": system + " 只输出合法 JSON，不要 Markdown。"},
                {"role": "user", "content": user},
            ],
            "temperature": 0.3,
        }
        headers = {
            "Authorization": f"Bearer {settings.llm_api_key}",
            "Content-Type": "application/json",
        }
        url = settings.llm_base_url.rstrip("/") + "/v1/chat/completions"
        with httpx.Client(timeout=40) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
        return extract_json(content, fallback)
    except Exception:
        return fallback


def chat_text(system: str, user: str, fallback: str) -> str:
    if not llm_enabled():
        return fallback
    try:
        payload = {
            "model": settings.llm_model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.5,
        }
        headers = {
            "Authorization": f"Bearer {settings.llm_api_key}",
            "Content-Type": "application/json",
        }
        url = settings.llm_base_url.rstrip("/") + "/v1/chat/completions"
        with httpx.Client(timeout=40) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        return fallback


def extract_json(text: str, fallback: dict) -> dict:
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                return fallback
        return fallback
