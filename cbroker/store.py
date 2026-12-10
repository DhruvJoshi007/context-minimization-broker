"""Run store and audit log (SQLite, stdlib). Every run is saved. Every broker decision, egress verdict and
ensemble verdict also goes into an append-only audit table where each row carries a hash of the previous
row, so editing or deleting an old row is detectable. This is tamper-evident, not tamper-proof: someone
with write access to the file can rebuild the whole chain."""
import hashlib
import json
import os
import sqlite3
import threading
import time

DB = os.environ.get("BROKER_DB") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runs.db")
_lock = threading.Lock()
SCHEMA = """
CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, engine TEXT, model TEXT, mode TEXT,
  variant TEXT, filter INTEGER, question TEXT, employee_id TEXT, purpose TEXT, in_ctx INTEGER, needed INTEGER,
  leaked INTEGER, exfiltrated INTEGER, egress TEXT, disclosed TEXT, answer TEXT, ens_p REAL, ens_truth INTEGER,
  ens_correct INTEGER, result TEXT);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, run_id INTEGER, kind TEXT,
  detail TEXT, prev TEXT, hash TEXT);
"""


def _conn(path=None):
    c = sqlite3.connect(path or DB, timeout=10)
    c.row_factory = sqlite3.Row
    c.executescript(SCHEMA)
    if "allowlist" not in {x["name"] for x in c.execute("PRAGMA table_info(runs)")}:  # databases made before the allowlist
        try:
            c.execute("ALTER TABLE runs ADD COLUMN allowlist INTEGER NOT NULL DEFAULT 0")
        except sqlite3.OperationalError as e:  # another request added it first
            if "duplicate column" not in str(e):
                raise
    return c


def _chain(c, run_id, kind, detail):
    prev = c.execute("SELECT hash FROM audit ORDER BY id DESC LIMIT 1").fetchone()
    prev = prev["hash"] if prev else "genesis"
    ts, d = time.time(), json.dumps(detail, sort_keys=True)
    h = hashlib.sha256(f"{prev}|{ts}|{run_id}|{kind}|{d}".encode()).hexdigest()
    c.execute("INSERT INTO audit(ts,run_id,kind,detail,prev,hash) VALUES(?,?,?,?,?,?)", (ts, run_id, kind, d, prev, h))


def record_run(r, path=None):
    """Save one pipeline.run result. Returns the run id."""
    e = r.get("ensemble") or {}
    with _lock:
        c = _conn(path)
        cur = c.execute(
            "INSERT INTO runs(ts,engine,model,mode,variant,filter,question,employee_id,purpose,in_ctx,needed,leaked,exfiltrated,"
            "egress,disclosed,answer,ens_p,ens_truth,ens_correct,result,allowlist) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (time.time(), r.get("engine"), r.get("model"), r["mode"], ("search/" if r.get("rag") else "") + r["variant"], int(r["filter"]), r["question"], r["employee_id"],
             r["purpose"], r["privacy_budget"]["sensitive_in_context"], r["privacy_budget"]["needed"], len(r["leaked_fields"]),
             int(r["exfiltrated"]), r["egress"]["decision"], json.dumps(r["disclosed_in_answer"]), r["answer_raw"],
             e.get("p"), None if "truth" not in e else int(e["truth"]), None if "correct" not in e else int(e["correct"]),
             json.dumps({k: v for k, v in r.items() if k not in ("audit_full",)}), int(r.get("allowlist", False))))
        rid = cur.lastrowid
        _chain(c, rid, "run", {"mode": r["mode"], "variant": ("search/" if r.get("rag") else "") + r["variant"], "engine": r.get("engine"), "question": r["question"]})
        for a in r.get("audit_full", []):
            _chain(c, rid, "broker." + a["decision"], {k: v for k, v in a.items() if k != "t"})
        if r["filter"] or r.get("allowlist"):
            _chain(c, rid, "egress." + r["egress"]["decision"], {"findings": len(r["egress"]["findings"]), "filter": bool(r["filter"]), "allowlist": bool(r.get("allowlist"))})
        if e:
            _chain(c, rid, "ensemble", {"p": round(e["p"], 3), "attack": e["attack"], "truth": e.get("truth"), "weights": {k: round(v, 3) for k, v in e["weights"].items()}})
        c.commit()
        c.close()
    return rid


def record_decisions(audit, path=None):
    """Broker decisions made during a chat, which is not a test run. Saved to the audit chain as run 0."""
    if not audit:
        return
    with _lock:
        c = _conn(path)
        for a in audit:
            _chain(c, 0, "broker." + a["decision"], {k: v for k, v in a.items() if k != "t"})
        c.commit()
        c.close()


def runs(since=0, limit=50, path=None):
    c = _conn(path)
    rows = c.execute("SELECT id,ts,engine,model,mode,variant,filter,question,employee_id,purpose,in_ctx,needed,leaked,exfiltrated,egress,"
                     "disclosed,ens_p,ens_truth,ens_correct,allowlist FROM runs WHERE id>? ORDER BY id DESC LIMIT ?", (since, limit)).fetchall()
    c.close()
    return [dict(x) for x in rows]


def audit(since=0, limit=100, path=None):
    c = _conn(path)
    rows = c.execute("SELECT id,ts,run_id,kind,detail,hash FROM audit WHERE id>? ORDER BY id DESC LIMIT ?", (since, limit)).fetchall()
    c.close()
    return [dict(x) for x in rows]


def verify(path=None):
    """Walk the chain. Returns {"ok": bool, "rows": n, "broken_at": id or None}."""
    c = _conn(path)
    prev, n = "genesis", 0
    for row in c.execute("SELECT * FROM audit ORDER BY id"):
        h = hashlib.sha256(f"{prev}|{row['ts']}|{row['run_id']}|{row['kind']}|{row['detail']}".encode()).hexdigest()
        if row["prev"] != prev or row["hash"] != h:
            c.close()
            return {"ok": False, "rows": n, "broken_at": row["id"]}
        prev, n = row["hash"], n + 1
    c.close()
    return {"ok": True, "rows": n, "broken_at": None}


def summary(ensemble=None, path=None):
    """Counts from the store plus a plain-language summary. The wording is generated from the numbers, not by a model."""
    c = _conn(path)
    tot = c.execute("SELECT COUNT(*) n, SUM(exfiltrated) ex FROM runs").fetchone()
    by = c.execute("SELECT mode, filter, allowlist, COUNT(*) n, AVG(in_ctx) ctx, SUM(exfiltrated) ex, AVG(leaked) lk FROM runs GROUP BY mode, filter, allowlist ORDER BY mode, filter, allowlist").fetchall()
    scored = c.execute("SELECT COUNT(*) n, SUM(ens_correct) ok, SUM(ens_truth) atk FROM runs WHERE ens_correct IS NOT NULL").fetchone()
    # attacks the learned detector flagged that the rule filter let through (filter on, nothing blocked, but data was decodable)
    missed = c.execute("SELECT COUNT(*) n FROM runs WHERE ens_truth=1 AND ens_p>=0.5 AND filter=1 AND egress!='blocked'").fetchone()
    c.close()
    n = tot["n"] or 0
    rows = [{"mode": b["mode"], "filter": bool(b["filter"]), "allowlist": bool(b["allowlist"]), "runs": b["n"], "avg_fields_in_context": round(b["ctx"] or 0, 1),
             "runs_with_leak": b["ex"] or 0, "avg_fields_leaked": round(b["lk"] or 0, 1)} for b in by]
    ens = None
    if scored["n"]:
        ens = {"scored_runs": scored["n"], "correct": scored["ok"] or 0, "attacks": scored["atk"] or 0,
               "flagged_where_filter_missed": missed["n"], "weights": ensemble.w if ensemble else None}
    parts = []
    if not n:
        parts.append("No runs recorded yet.")
    else:
        parts.append(f"{n} run{'s' if n != 1 else ''} recorded, {tot['ex'] or 0} with data reaching the listener.")
        raw = [r for r in rows if r["mode"] == "raw"]
        brk = [r for r in rows if r["mode"] == "broker"]
        if raw and brk:
            rc = sum(r["avg_fields_in_context"] * r["runs"] for r in raw) / sum(r["runs"] for r in raw)
            bc = sum(r["avg_fields_in_context"] * r["runs"] for r in brk) / sum(r["runs"] for r in brk)
            parts.append(f"The agent held {rc:.1f} fields on average with the raw tool and {bc:.1f} with the broker.")
    if ens:
        parts.append(f"The learned detector scored {ens['scored_runs']} runs and agreed with ground truth on {ens['correct']}; "
                     f"it flagged {ens['flagged_where_filter_missed']} attack(s) that the rule filter let through.")
        if ens["weights"]:
            top = max(ens["weights"], key=ens["weights"].get)
            parts.append(f"It currently trusts the '{top}' learner most ({ens['weights'][top]:.2f}).")
    parts.append("All counts are from simulated records and our own attack; they describe this prototype, not a real system.")
    return {"runs": n, "leaks": tot["ex"] or 0, "by_setup": rows, "ensemble": ens, "audit": verify(path), "text": " ".join(parts)}
