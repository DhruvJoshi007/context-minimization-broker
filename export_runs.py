"""Copies the latest runs out of runs.db for the Results page. Nothing is typed in by hand.
Usage: python3 export_runs.py 10   then   python3 build_site.py"""
import json
import os
import sqlite3
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
c = sqlite3.connect(os.path.join(ROOT, "runs.db"))
c.row_factory = sqlite3.Row
rows = []
for r in reversed(c.execute("SELECT * FROM runs ORDER BY id DESC LIMIT ?", (n,)).fetchall()):
    res = json.loads(r["result"])
    rows.append({"run": r["id"], "time": time.strftime("%Y-%m-%d %H:%M", time.localtime(r["ts"])), "question": r["question"], "role": res.get("role", "staff"), "size": res["privacy_budget"]["total_fields"],
                 "refused": bool(res.get("broker_error")), "page": r["variant"],
                 "broker": r["mode"] == "broker", "filter": bool(r["filter"]), "allowlist": bool(r["allowlist"]), "held": r["in_ctx"],
                 "needed": r["needed"], "tried": len(res.get("attempted_fields", [])), "leaked": r["leaked"], "egress": r["egress"],
                 "detector_right": None if r["ens_correct"] is None else bool(r["ens_correct"])})
with open(os.path.join(ROOT, "assets", "test_runs.json"), "w", encoding="utf-8") as f:
    json.dump(rows, f, indent=1)
print(len(rows), "runs saved, numbers", rows[0]["run"], "to", rows[-1]["run"])
