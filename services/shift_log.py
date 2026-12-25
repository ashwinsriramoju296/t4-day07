#!/usr/bin/env python3
"""Shift log service.

Simulated stand-in for the client's shift log.
Stores shift records in memory and answers lookups by site.
No cloud account, no API key.
"""
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = os.environ.get("SHIFT_LOG_HOST", "127.0.0.1")
PORT = int(os.environ.get("SHIFT_LOG_PORT", "8102"))

SHIFTS = []
STARTED_AT = time.time()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("[shift-log] " + (fmt % args) + "\n")

    def _send(self, code, body):
        data = json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self._send(200, {"status": "ok", "service": "shift-log", "shifts": len(SHIFTS), "uptime_s": round(time.time() - STARTED_AT, 1)})
        elif self.path == "/shifts":
            self._send(200, {"shifts": SHIFTS})
        elif self.path.startswith("/shifts/open"):
            site = self.path.split("site_id=")[-1] if "site_id=" in self.path else None
            open_shifts = [s for s in SHIFTS if s.get("open") and (site is None or s.get("site_id") == site)]
            self._send(200, {"open": open_shifts})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/shifts":
            self._send(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        try:
            shift = json.loads(raw.decode("utf-8"))
        except Exception as exc:
            self._send(400, {"error": "bad json: %s" % exc})
            return
        required = ["shift_id", "site_id", "operator", "opened_at"]
        missing = [k for k in required if k not in shift]
        if missing:
            self._send(400, {"error": "missing fields: %s" % ",".join(missing)})
            return
        shift.setdefault("open", True)
        SHIFTS.append(shift)
        self._send(201, {"accepted": True, "shift_id": shift["shift_id"], "count": len(SHIFTS)})


def main():
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    sys.stderr.write("[shift-log] listening on http://%s:%d\n" % (HOST, PORT))
    server.serve_forever()


if __name__ == "__main__":
    main()
