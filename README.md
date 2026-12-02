# SAP L1 Ticket Triage

A small demo of what an AI-assisted L1 desk for an SAP AMS team could look like. Paste an incident and you get:

- **Category and priority** (P1–P3) from deterministic rules, with the exact phrases that matched, so an AMS lead can see *why*
- **IDs pulled from the text**: IDoc number, sales order, transport request, user ID, T-code
- **Where to look first**: the standard SAP transaction codes for that incident type (WE02/BD87, SM37, ST22, SU53, OB52, VKM1, VK13, STMS, SM12, SU01)
- **A runbook**: L1 steps, likely causes, what to ask the user for, and when to escalate to L2/L3
- **A draft reply** to the ticket raiser: written by Gemini (falls back to a second model, then to a template), grounded in the triage result. The analyst edits and approves it before sending.

## Why it's built this way
- **Rules classify, the LLM only writes.** In enterprise support, a wrong category routes a ticket to the wrong team. Rules are predictable, auditable and fast (~3 ms); the LLM is used where it's strong (tone, phrasing) and can't change the routing.
- **Human in the loop.** Nothing is sent automatically. P1s and low-confidence tickets route to L2.
- **Fails safe.** No API key or a model outage still gives a usable triage and a template reply.

## Run it
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
export GEMINI_API_KEY=...        # optional; without it the reply uses a template
.venv/bin/uvicorn app:app --port 8077
```
Open http://localhost:8077 and pick a sample ticket.

```bash
.venv/bin/python -m pytest -q    # 5 tests
.venv/bin/python eval.py         # classifier + priority on 12 labelled sample tickets
```

## Honest limits
- The knowledge base (`kb.py`) covers 10 common L1/L2 incident types and was written by hand from standard SAP practice. It is not connected to a real SAP system.
- The 12 sample tickets were written alongside the rules, so `eval.py` is a sanity check, not an accuracy claim. A real deployment would be measured on the customer's historical tickets.
- Next steps with a real AMS team: learn categories from their ticket history, connect read-only to SAP (IDoc status, SM37 job logs, ST22 dumps) to confirm the cause automatically, and track adoption (how often analysts accept the triage and the draft as-is).

## Files
`kb.py` runbooks and patterns · `triage.py` classifier, priority, ID extraction · `llm.py` reply drafting with fallback · `app.py` FastAPI · `static/index.html` UI · `samples.json` sample tickets · `eval.py`, `test_triage.py`
