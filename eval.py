"""Evaluate the classifier and priority rules on the labelled sample tickets.
Run: python3 eval.py"""
import json
from pathlib import Path

from triage import triage

cases = json.loads((Path(__file__).parent / "samples.json").read_text())
cat_ok = pri_ok = 0
for c in cases:
    t = triage(c["text"])
    ok_c, ok_p = t.category == c["expected"], t.priority == c["expected_priority"]
    cat_ok += ok_c; pri_ok += ok_p
    mark = "OK " if ok_c and ok_p else "XX "
    print(f"{mark}{t.category:<15} (exp {c['expected']:<15}) {t.priority} (exp {c['expected_priority']})  conf={t.confidence}  matched={t.matched}")
print(f"\ncategory accuracy {cat_ok}/{len(cases)}   priority accuracy {pri_ok}/{len(cases)}")
