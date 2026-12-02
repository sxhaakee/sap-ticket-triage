from fastapi.testclient import TestClient

from app import app
from llm import template_reply
from triage import triage

client = TestClient(app)


def test_idoc_status_51_extracts_number():
    t = triage("Inbound ORDERS IDoc 0000004512398 in status 51")
    assert t.category == "idoc_error"
    assert t.extracted["idoc_number"] == ["0000004512398"]
    assert "IDoc number" not in t.missing_info


def test_p1_routes_to_l2():
    t = triage("Production down: all users get a dump in VA01")
    assert t.priority == "P1" and t.route == "L2"


def test_unknown_goes_to_human():
    t = triage("Fiori tile looks different")
    assert t.category == "unknown" and t.route == "L2"


def test_template_reply_asks_for_missing_info():
    t = triage("Getting not authorized error").to_dict()
    assert "User ID" in template_reply("x", t)


def test_api_end_to_end(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    r = client.post("/api/triage", json={"text": "Transport DEVK904512 failed with return code 8"})
    body = r.json()
    assert r.status_code == 200
    assert body["triage"]["category"] == "transport"
    assert body["triage"]["extracted"]["transport"] == ["DEVK904512"]
    assert body["reply"]["source"].startswith("template")
