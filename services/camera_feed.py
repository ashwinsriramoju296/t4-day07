#!/usr/bin/env python3
"""Camera event feed service.

Simulated stand-in for the client's camera event feed.
Accepts camera events over HTTP and keeps them in memory.
No cloud account, no API key.
"""
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = os.environ.get("CAMERA_FEED_HOST", "127.0.0.1")
PORT = int(os.environ.get("CAMERA_FEED_PORT", "8101"))

EVENTS = []
STARTED_AT = time.time()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("[camera-feed] " + (fmt % args) + "\n")

    def _send(self, code, body):
        data = json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self._send(200, {"status": "ok", "service": "camera-feed", "events": len(EVENTS), "uptime_s": round(time.time() - STARTED_AT, 1)})
        elif self.path == "/events":
            self._send(200, {"events": EVENTS})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/events":
            self._send(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        try:
            event = json.loads(raw.decode("utf-8"))
        except Exception as exc:
            self._send(400, {"error": "bad json: %s" % exc})
            return
        required = ["event_id", "site_id", "camera_id", "ts", "kind"]
        missing = [k for k in required if k not in event]
        if missing:
            self._send(400, {"error": "missing fields: %s" % ",".join(missing)})
            return
        EVENTS.append(event)
        self._send(201, {"accepted": True, "event_id": event["event_id"], "count": len(EVENTS)})


def main():
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    sys.stderr.write("[camera-feed] listening on http://%s:%d\n" % (HOST, PORT))
    server.serve_forever()


if __name__ == "__main__":
    main()
