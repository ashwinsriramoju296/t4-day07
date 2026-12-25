#!/usr/bin/env python3
"""Small model endpoint.

Simulated model service. Scores a camera event and returns an alert
decision. The scoring is deterministic and rule based, so it runs with
no GPU, no cloud account and no API key. It stands in for the client's
small model endpoint.
"""
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = os.environ.get("MODEL_ENDPOINT_HOST", "127.0.0.1")
PORT = int(os.environ.get("MODEL_ENDPOINT_PORT", "8103"))

# Deterministic scoring rules. Each kind maps to a base score.
BASE_SCORES = {
    "spill": 0.92,
    "person_restricted": 0.85,
    "nozzle_left": 0.78,
    "vehicle_blocked": 0.55,
    "motion": 0.20,
}
STARTED_AT = time.time()


def score(event):
    kind = event.get("kind", "unknown")
    base = BASE_SCORES.get(kind, 0.10)
    # Slightly boost when a confidence value is present and high.
    conf = event.get("confidence")
    if isinstance(conf, (int, float)):
        base = max(base, min(1.0, (base + conf) / 2.0))
    alert = base >= 0.6
    reason = "kind=%s base_score=%.2f threshold=0.60" % (kind, base)
    return {"score": round(base, 3), "alert": alert, "reason": reason}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("[model-endpoint] " + (fmt % args) + "\n")

    def _send(self, code, body):
        data = json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self._send(200, {"status": "ok", "service": "model-endpoint", "uptime_s": round(time.time() - STARTED_AT, 1)})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/predict":
            self._send(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        try:
            event = json.loads(raw.decode("utf-8"))
        except Exception as exc:
            self._send(400, {"error": "bad json: %s" % exc})
            return
        result = score(event)
        result["event_id"] = event.get("event_id")
        self._send(200, result)


def main():
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    sys.stderr.write("[model-endpoint] listening on http://%s:%d\n" % (HOST, PORT))
    server.serve_forever()


if __name__ == "__main__":
    main()
