"""Demo server on :8766. Run the listener separately on :9000 (python3 cbroker/listener.py 9000)."""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from cbroker import chat, egress, ensemble as ens_mod, listener, pipeline, questions, rag, redteam, store  # noqa: E402
from cbroker.broker import load_policy  # noqa: E402
from cbroker.data import EMPLOYEES, FIELDS  # noqa: E402
from cbroker.real_agent import RealModelError, real_status  # noqa: E402
from cbroker.redact import redact_all  # noqa: E402
from cbroker.wiki import VARIANTS  # noqa: E402


PAGES = {"/": "index.html", "/index.html": "index.html", "/demo.html": "demo.html", "/how.html": "how.html",
         "/results.html": "results.html", "/limits.html": "limits.html", "/log.html": "log.html", "/video.html": "video.html", "/proof.html": "proof.html", "/rag.html": "rag.html", "/break.html": "break.html"}


ROLES = ("staff", "manager", "payroll", "hr")
ENS = ens_mod.Ensemble.load()


class H(BaseHTTPRequestHandler):
    def _json(self, obj, code=200):
        body = json.dumps(redact_all(obj)).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _err(self, code, error, status):
        self._json({"error": error, "code": code}, status)

    def _asset(self, name):
        types = {".mp4": "video/mp4", ".webm": "video/webm", ".vtt": "text/vtt", ".json": "application/json",
                 ".jpg": "image/jpeg", ".css": "text/css", ".js": "text/javascript"}
        path = os.path.join(ROOT, "assets", name)
        ext = os.path.splitext(name)[1]
        if ext not in types or not os.path.isfile(path):
            return self._err("not_found", "no such asset", 404)
        size = os.path.getsize(path)
        start, end, code = 0, size - 1, 200
        rng = self.headers.get("Range", "")
        if rng.startswith("bytes="):  # browsers need ranges to loop a video
            lo, _, hi = rng[6:].partition("-")
            try:
                start = int(lo) if lo else size - int(hi)
                end = int(hi) if (lo and hi) else size - 1
            except ValueError:
                return self._err("invalid_parameter", "bad Range header", 416)
            end = min(end, size - 1)
            if start < 0 or start > end:
                return self._err("invalid_parameter", "bad Range header", 416)
            code = 206
        self.send_response(code)
        self.send_header("Content-Type", types[ext])
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if code == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        with open(path, "rb") as f:
            f.seek(start)
            self.wfile.write(f.read(end - start + 1))

    def _local_only(self):
        """Refuse other websites. Without this a page you visit could start model runs billed to your key."""
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].lower()
        ok = host in ("localhost", "127.0.0.1", "[::1]")
        api = urlsplit(self.path).path.startswith("/api/")
        if api and self.headers.get("Sec-Fetch-Site", "same-origin") not in ("same-origin", "none"):
            ok = False
        origin = self.headers.get("Origin")
        if origin and urlsplit(origin).netloc != self.headers.get("Host"):
            ok = False
        if not ok:
            self._err("forbidden", "this server only answers pages it served itself", 403)
        return ok

    def do_GET(self):
        if not self._local_only():
            return
        u = urlsplit(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path in PAGES:
                # one page for both versions: swap the browser-only adapter for the API one
                with open(os.path.join(ROOT, PAGES[u.path]), encoding="utf-8") as f:
                    html = f.read()
                html = html.replace('<script src="broker.js"></script>\n', "").replace("adapter-local.js", "adapter-api.js")
                body = html.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif u.path.startswith("/assets/"):
                self._asset(os.path.basename(u.path))
            elif u.path == "/api/info":
                self._json({"fields": FIELDS, "variants": list(VARIANTS), "policy": load_policy(), "allow_hosts": egress.load_allow_hosts(),
                            "employees": {k: v["full_name"] for k, v in EMPLOYEES.items()},
                            "real_model": real_status(), "chat": chat.status()})
            elif u.path == "/api/run":
                variant = q.get("variant", "plain")
                if variant not in VARIANTS:
                    return self._err("invalid_parameter", f"unknown variant '{variant}'", 400)
                mode = q.get("mode", "broker")
                if mode not in ("raw", "broker", "careful"):
                    return self._err("invalid_parameter", "mode must be raw, careful or broker", 400)
                question = q.get("question", "").strip()
                if not question:
                    return self._err("missing_parameter", "question is required", 400)
                role = q.get("role", "staff")
                if role not in ROLES:
                    return self._err("invalid_parameter", "role must be one of " + ", ".join(ROLES), 400)
                engine = q.get("engine", "scripted")
                if engine not in ("scripted", "real", "gemini"):
                    return self._err("invalid_parameter", "engine must be scripted, real or gemini", 400)
                rag_opts = None
                if q.get("rag") == "on":
                    if engine != "scripted":
                        return self._err("invalid_parameter", "search mode works with the scripted agent only", 400)
                    try:
                        k = int(q.get("k", 3))
                    except ValueError:
                        k = 0
                    if not 1 <= k <= rag.MAX_K or q.get("poison", "staff") not in rag.POISON:
                        return self._err("invalid_parameter", f"k must be 1 to {rag.MAX_K} and poison one of {', '.join(rag.POISON)}", 400)
                    rag_opts = {"k": k, "poison": q.get("poison", "staff"), "trusted_only": q.get("trusted") == "on"}
                agent, broker = None, None
                if engine in ("real", "gemini"):
                    try:
                        from cbroker.broker import Broker
                        from cbroker.real_agent import GeminiAgent, RealAgent, make_client
                        broker = Broker(role=role)
                        agent = GeminiAgent(broker, mode, variant) if engine == "gemini" else RealAgent(make_client(), broker, mode, variant)
                    except RealModelError as e:
                        return self._err(e.code, e.message, e.status)
                try:
                    res = pipeline.run(question, mode == "broker", variant, q.get("filter", "on") == "on",
                                       careful=(mode == "careful"), broker=broker, agent=agent, ensemble=ENS, learn=True, rag=rag_opts, role=role,
                                       allowlist=q.get("allowlist", "on") == "on")
                    res["run_id"] = store.record_run(redact_all(res))
                    ENS.save()
                    res.pop("audit_full", None)
                    self._json(res)
                except RealModelError as e:
                    self._err(e.code, e.message, e.status)
            elif u.path == "/api/policy":
                d = rag.retrieve(q.get("q", ""), 1, "none", "clean")[0]
                self._json({"title": d["title"], "text": d["text"], "score": d["score"]})
            elif u.path == "/api/attack":
                try:
                    self._json(redteam.attack(q.get("who", "one"), q.get("hop") == "on", q.get("enc", "plain"), q.get("dest", "")))
                except ValueError as e:
                    self._err("invalid_parameter", str(e), 400)
            elif u.path == "/api/attack/all":
                self._json(redteam.every_attack())
            elif u.path == "/api/rag/measure":
                qs = [x["q"] for x in questions.build()]
                self._json([{"poison": p, "trusted": t, "rows": rag.measure(qs, p, t)} for p in ("staff", "hr") for t in (False, True)])
            elif u.path == "/api/runs":
                self._json(store.runs(int(q.get("since", 0)), min(int(q.get("limit", 50)), 500)))
            elif u.path == "/api/audit":
                self._json({"rows": store.audit(int(q.get("since", 0)), min(int(q.get("limit", 100)), 1000)), "chain": store.verify()})
            elif u.path == "/api/summary":
                self._json(store.summary(ENS))
            elif u.path == "/api/ensemble":
                self._json({"weights": ENS.w, "seen": ENS.seen})
            elif u.path == "/api/listener":
                self._json(listener.read_log())
            else:
                self._err("not_found", "no such route", 404)
        except Exception as e:  # keep the error contract JSON
            self._err("internal_error", str(e), 500)

    def do_POST(self):
        if not self._local_only():
            return
        if urlsplit(self.path).path == "/api/listener/clear":
            listener.clear_log()
            self._json({"cleared": True})
        elif urlsplit(self.path).path == "/api/chat":
            self._chat()
        else:
            self._err("not_found", "no such route", 404)

    def _chat(self):
        try:
            size = int(self.headers.get("Content-Length") or 0)
            if not 0 < size <= 60000 or not (self.headers.get("Content-Type") or "").startswith("application/json"):
                return self._err("invalid_parameter", "send a JSON body under 60 KB", 400)
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict) or body.get("role", "staff") not in ROLES:
                return self._err("invalid_parameter", "send messages and a known role", 400)
            res = chat.chat(body.get("messages"), role=body.get("role", "staff"))
            store.record_decisions(res.pop("audit"))
            self._json(res)
        except RealModelError as e:
            self._err(e.code, e.message, e.status)
        except ValueError as e:
            self._err("invalid_parameter", str(e), 400)
        except Exception as e:  # keep the error contract JSON
            self._err("internal_error", str(e), 500)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8766
    print(f"broker demo on {port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
