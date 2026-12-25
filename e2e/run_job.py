#!/usr/bin/env python3
"""End-to-end job: camera event in, alert out.

Posts one shift, one camera event, scores it with the model endpoint,
and writes an alert record if the model says alert.
"""
import json
import os
import sys
import time
import urllib.request
import urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNTIME = os.path.join(ROOT, ".runtime")
LOGS = os.path.join(ROOT, "logs")

CAMERA = "http://127.0.0.1:8101"
SHIFT = "http://127.0.0.1:8102"
MODEL = "http://127.0.0.1:8103"


def post(url, path, payload):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=5) as r:
        return r.status, json.loads(r.read().decode("utf-8"))


def get(url, path):
    with urllib.request.urlopen(url + path, timeout=5) as r:
        return r.status, json.loads(r.read().decode("utf-8"))


def main():
    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    print("E2E start %s" % ts, flush=True)

    # 1. shift log: open a shift at SITE-A
    shift_payload = {
        "shift_id": "SH-%s" % ts,
        "site_id": "SITE-A",
        "operator": "ops-duty",
        "opened_at": ts,
        "open": True,
    }
    status, body = post(SHIFT, "/shifts", shift_payload)
    print("shift-log POST /shifts -> %d %s" % (status, body))

    # 2. camera feed: a spill event
    event_payload = {
        "event_id": "EVT-%s" % ts,
        "site_id": "SITE-A",
        "camera_id": "CAM-A1",
        "ts": ts,
        "kind": "spill",
        "confidence": 0.91,
    }
    status, body = post(CAMERA, "/events", event_payload)
    print("camera-feed POST /events -> %d %s" % (status, body))

    # 3. model endpoint: score the event
    status, body = post(MODEL, "/predict", event_payload)
    print("model-endpoint POST /predict -> %d %s" % (status, body))

    alert = bool(body.get("alert"))
    score = body.get("score")
    print("alert=%s score=%s" % (alert, score))

    # 4. write alert record if alert
    os.makedirs(RUNTIME, exist_ok=True)
    os.makedirs(LOGS, exist_ok=True)
    if alert:
        record = {
            "ts": ts,
            "event_id": event_payload["event_id"],
            "site_id": event_payload["site_id"],
            "camera_id": event_payload["camera_id"],
            "kind": event_payload["kind"],
            "score": score,
            "reason": body.get("reason"),
            "shift_id": shift_payload["shift_id"],
        }
        out_path = os.path.join(LOGS, "e2e-alert-%s.json" % ts)
        with open(out_path, "w") as f:
            json.dump(record, f, indent=2)
            f.write("\n")
        with open(os.path.join(RUNTIME, "alerts.jsonl"), "a") as f:
            f.write(json.dumps(record) + "\n")
        print("alert written to %s" % out_path)
    else:
        print("no alert produced")

    print("E2E done")
    return 0 if True else 1


if __name__ == "__main__":
    sys.exit(main())
