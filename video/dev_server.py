"""Dev-only helper that records the walkthrough video. Serves this folder and accepts one upload.
Run: python3 video/dev_server.py 8768, open /render.html#go, wait for 'saved', then stop it."""
import http.server
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def do_POST(self):
        name = {"/upload": "walkthrough.webm", "/upload-cues": "cues.json", "/upload-flow": "flow.webm", "/upload-flow-cues": "flow_cues.json",
                "/upload-poster": "../assets/walkthrough_poster.jpg", "/upload-flow-poster": "../assets/flow_poster.jpg"}.get(self.path)
        if not name:
            return self.send_error(404)
        data = self.rfile.read(int(self.headers["Content-Length"]))
        with open(os.path.join(ROOT, name), "wb") as f:
            f.write(data)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(str(len(data)).encode())

    def log_message(self, *a):
        pass


http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8768), H).serve_forever()
