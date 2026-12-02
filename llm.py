"""Draft the reply to the ticket raiser. Gemini first, then a deterministic template.

The LLM only writes the message. It is given the triage result and told not to invent
T-codes or causes, so the content stays grounded in the runbook. The analyst reviews it
before sending (human-in-the-loop).
"""
import json
import os

import httpx

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
MODELS = ["gemini-2.5-flash", "gemini-2.5-flash-lite"]


def template_reply(ticket: str, t: dict) -> str:
    lines = [f"Hi, thanks for raising this. It looks like a {t['label'].lower()} ({t['priority']})."]
    if t["missing_info"]:
        lines.append("To resolve it quickly, please share: " + "; ".join(t["missing_info"]) + ".")
    if t["route"] == "L2":
        lines.append("I've routed this to our L2 team, who will pick it up shortly.")
    else:
        lines.append("We're checking it now and will update you once it's fixed.")
    return " ".join(lines)


def draft_reply(ticket: str, t: dict) -> dict:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        return {"text": template_reply(ticket, t), "source": "template (no GEMINI_API_KEY set)"}
    prompt = (
        "You are an L1 SAP support analyst. Write a short, polite reply (60-90 words) to the user who raised this ticket. "
        "Use ONLY the triage facts below; do not invent transaction codes, causes or timelines. "
        "Ask for the missing information if any. Plain text, no markdown, no greeting name.\n\n"
        f"TICKET:\n{ticket}\n\nTRIAGE:\n{json.dumps({k: t[k] for k in ('label','priority','route','missing_info','causes')})}"
    )
    body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.2, "maxOutputTokens": 300}}
    last = "empty response"
    for model in MODELS:
        try:
            r = httpx.post(GEMINI_URL.format(model=model), headers={"x-goog-api-key": key}, json=body, timeout=20)
            r.raise_for_status()
            text = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
            if text:
                return {"text": text, "source": model}
        except Exception as e:  # fall through to the next model, then to the template
            last = f"{type(e).__name__}"
    return {"text": template_reply(ticket, t), "source": f"template (Gemini failed: {last})"}
