"""SAP L1 ticket triage demo. Run: uvicorn app:app --reload"""
import json
import time
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from llm import draft_reply
from triage import triage

ROOT = Path(__file__).parent
app = FastAPI(title="SAP L1 Ticket Triage")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


class Ticket(BaseModel):
    text: str


@app.get("/")
def index():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/api/samples")
def samples():
    return json.loads((ROOT / "samples.json").read_text())


@app.post("/api/triage")
def run(ticket: Ticket):
    t0 = time.perf_counter()
    t = triage(ticket.text).to_dict()
    t_rules = round((time.perf_counter() - t0) * 1000, 1)
    reply = draft_reply(ticket.text, t)
    return {"triage": t, "reply": reply, "timing_ms": {"rules": t_rules, "total": round((time.perf_counter() - t0) * 1000)}}
