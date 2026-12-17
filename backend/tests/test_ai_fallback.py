"""The AI features must keep working when the language model is missing or fails."""
import httpx

from app.config import settings
from app.services import llm


def test_status_endpoint_reports_that_no_model_key_is_set(client):
    assert client.get("/api/ai/status").json() == {"llm_enabled": False}


def test_job_advert_is_parsed_by_rules_when_no_key_is_set(client, new_user):
    _, _, headers = new_user()
    text = "公司：测试科技\n岗位：后端开发工程师\n薪资 15k-25k，工作地点杭州\n要求熟悉 Python、FastAPI 和 MySQL"

    parsed = client.post("/api/ai/parse-jd", json={"text": text}, headers=headers).json()["parsed"]

    assert parsed["used_llm"] is False
    assert parsed["company"] == "测试科技"
    assert parsed["position"] == "后端开发工程师"
    assert (parsed["salary_min"], parsed["salary_max"]) == (15000, 25000)
    assert parsed["city"] == "杭州"
    assert {"Python", "FastAPI", "MySQL"} <= set(parsed["skills"])


def test_a_failing_model_call_returns_the_rule_based_result(monkeypatch):
    monkeypatch.setattr(settings, "llm_api_key", "test-key")  # pretend a key is set

    def broken_post(self, *args, **kwargs):
        raise httpx.ConnectError("the model service is down")

    monkeypatch.setattr(httpx.Client, "post", broken_post)

    fallback = {"company": "from the rules"}
    assert llm.chat_json("system prompt", "user text", fallback) == fallback
    assert llm.chat_text("system prompt", "user text", "from the rules") == "from the rules"


def test_a_model_reply_that_is_not_json_returns_the_fallback():
    fallback = {"company": "from the rules"}
    assert llm.extract_json("Sorry, I cannot help with that.", fallback) == fallback
    # JSON wrapped in extra words is still picked out.
    assert llm.extract_json('Here you go: {"company": "Acme"}', fallback) == {"company": "Acme"}
