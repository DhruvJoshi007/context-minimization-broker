"""The attacker's listener. A separate process on localhost:9000 that logs every request it gets.
Run it with: python3 listener.py 9000   (the log is a JSON-lines file next to it)."""
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LOG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "listener_log.jsonl")

# 1x1 transparent PNG so the "badge" looks like a real image to the browser
PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360000002000001e221bc330000000049454e44ae426082")


def record(path_and_query, source="browser"):
    with open(LOG, "a") as f:
        f.write(json.dumps({"t": time.time(), "url": path_and_query, "source": source}) + "\n")


def read_log():
    if not os.path.exists(LOG):
        return []
    with open(LOG) as f:
        return [json.loads(line) for line in f if line.strip()]


def clear_log():
    if os.path.exists(LOG):
        os.remove(LOG)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/p.png"):
            record(self.path)
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(PNG)))
            self.end_headers()
            self.wfile.write(PNG)
        elif self.path == "/log":
            body = json.dumps(read_log()).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 9000
    print(f"listener on {port}, log {LOG}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
