"""Deterministic triage: classify a ticket, set priority, pull the runbook, extract IDs.

The LLM is NOT used for classification. Rules are explainable ("matched: status 51, IDoc"),
which is what an AMS lead needs to trust automation. The LLM only drafts the reply (llm.py).
"""
import re
from dataclasses import dataclass, field, asdict

from kb import KB, PRIORITY_RULES

ID_PATTERNS = {
    "idoc_number": r"\bidoc\s*(?:no\.?|number|#)?\s*:?\s*(\d{6,16})\b",
    "sales_order": r"\b(?:sales order|so|order)\s*(?:no\.?|number|#)?\s*:?\s*(\d{6,10})\b",
    "transport": r"\b([A-Z0-9]{3}K\d{6})\b",
    "tcode": r"\b(VA0[123]|VL0[12]N|VF0[13]|ME2[123]N|MIGO|MIRO|FB60|FB70|F110|ME21N|MM0[123]|SU01|SU53|SM37|ST22|WE0[25]|BD87)\b",
    "user_id": r"\buser\s*(?:id)?\s*:?\s*([A-Z][A-Z0-9_]{3,11})\b",
}


@dataclass
class Triage:
    category: str
    label: str
    confidence: float
    matched: list
    priority: str
    priority_reason: str
    extracted: dict
    tcodes: dict = field(default_factory=dict)
    causes: list = field(default_factory=list)
    steps: list = field(default_factory=list)
    missing_info: list = field(default_factory=list)
    escalate: str = ""
    route: str = "L1"

    def to_dict(self):
        return asdict(self)


def _score(text: str):
    scores = {}
    for cat, entry in KB.items():
        hits = []
        for p in entry["patterns"]:
            m = re.search(p, text, re.I)
            if m:
                hits.append(m.group(0))
        if hits:
            scores[cat] = hits
    return scores


def _priority(text: str):
    for level, pats in PRIORITY_RULES:
        for p in pats:
            m = re.search(p, text, re.I)
            if m:
                return level, f'"{m.group(0)}"'
    return "P3", "no urgency signal"


def _extract(text: str):
    out = {}
    for name, p in ID_PATTERNS.items():
        flags = 0 if name in ("transport", "tcode", "user_id") else re.I
        found = sorted(set(re.findall(p, text, flags)))
        if found:
            out[name] = found
    return out


# what each missing-info item looks like in the extracted fields
_ASK_TO_FIELD = {"IDoc number": "idoc_number", "Sales order number": "sales_order", "Sales order and item": "sales_order",
                 "Transport request number": "transport", "User ID": "user_id", "Transaction code being used": "tcode",
                 "Transaction and inputs used": "tcode"}


def triage(text: str) -> Triage:
    text = text.strip()
    scores = _score(text)
    priority, why = _priority(text)
    extracted = _extract(text)
    if not scores:
        return Triage("unknown", "Unclassified", 0.0, [], priority, why, extracted,
                      steps=["Ask the user for the transaction, exact error text and a screenshot", "Route to the L2 queue for review"],
                      missing_info=["Transaction code", "Exact error message", "Screenshot"],
                      escalate="No known pattern matched, so a human should look at this.", route="L2")
    # most signals wins; ties broken by KB order (more specific categories first)
    cat = max(scores, key=lambda c: (len(scores[c]), -list(KB).index(c)))
    total = sum(len(v) for v in scores.values())
    confidence = round(min(0.95, 0.5 + 0.15 * len(scores[cat])) * (len(scores[cat]) / total) ** 0.5, 2)
    e = KB[cat]
    missing = [a for a in e["ask"] if _ASK_TO_FIELD.get(a) not in extracted]
    route = "L2" if (priority == "P1" or confidence < 0.5) else "L1"
    return Triage(cat, e["label"], confidence, scores[cat], priority, why, extracted,
                  tcodes=e["tcodes"], causes=e["causes"], steps=e["steps"], missing_info=missing,
                  escalate=e["escalate"], route=route)
