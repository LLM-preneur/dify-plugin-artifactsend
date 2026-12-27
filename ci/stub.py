"""Stands in for the ArtifactSend API, with answers recorded from a real server. Used only by .github/workflows/dify.yml."""

import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ANSWERS = json.loads((Path(__file__).parent / "answers.json").read_text())
KEY = "as_test_key_for_ci"


class Api(BaseHTTPRequestHandler):
    def answer(self):
        size = int(self.headers.get("content-length") or 0)
        body = json.loads(self.rfile.read(size) or b"{}") if size else {}
        path = self.path.split("?")[0].removeprefix("/api/v1")
        key = f"{self.command} " + re.sub(r"^/(links|artifacts)/[^/]+", r"/\1/ID", path)
        if self.headers.get("authorization") != f"Bearer {KEY}":
            status, out = 401, {"error": {"code": "unauthorized", "message": "This API key does not work."}}
        elif key in ANSWERS:
            status, out = 201 if self.command == "POST" else 200, ANSWERS[key]
            if body.get("title"):
                out = {**out, "title": body["title"]}
        else:
            status, out = 404, {"error": {"code": "not_found", "message": f"No answer recorded for {key}."}}
        print(status, key, "client", self.headers.get("x-client"), file=sys.stderr, flush=True)
        data = json.dumps(out).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = do_PATCH = answer

    def log_message(self, *_):
        pass


ThreadingHTTPServer(("0.0.0.0", 4700), Api).serve_forever()
