#!/usr/bin/env python3
"""Deploy layer for the t4-day07 simulated client stack.

Steps:
  1. install       create .venv, install requirements.txt
  2. config-check  validate config files
  3. start         start the 3 services in the background
  4. health        check all 3 health endpoints

No cloud account and no API key are required.
"""
import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request
import urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNTIME = os.path.join(ROOT, ".runtime")
VENV = os.path.join(ROOT, ".venv")
PYTHON = os.path.join(VENV, "bin", "python")

SERVICES = [
    ("camera-feed", "services/camera_feed.py", 8101, "CAMERA_FEED_PORT"),
    ("shift-log", "services/shift_log.py", 8102, "SHIFT_LOG_PORT"),
    ("model-endpoint", "services/model_endpoint.py", 8103, "MODEL_ENDPOINT_PORT"),
]


def step(name):
    print("== %s ==" % name, flush=True)


def run_install():
    step("install")
    if not os.path.exists(VENV):
        print("creating venv at .venv")
        subprocess.run([sys.executable, "-m", "venv", VENV], check=True, cwd=ROOT)
    else:
        print("venv already present, reusing")
    req = os.path.join(ROOT, "requirements.txt")
    print("pip install -r requirements.txt")
    subprocess.run([PYTHON, "-m", "pip", "install", "--quiet", "-r", req], check=True, cwd=ROOT)
    print("install: OK")
    return True


def run_config_check():
    step("config-check")
    sites_path = os.path.join(ROOT, "config", "sites.json")
    thr_path = os.path.join(ROOT, "config", "thresholds.json")
    with open(sites_path) as f:
        sites = json.load(f)
    with open(thr_path) as f:
        thr = json.load(f)
    assert "sites" in sites and len(sites["sites"]) == 3, "expected 3 sites"
    for s in sites["sites"]:
        assert "id" in s and "cameras" in s and len(s["cameras"]) >= 1, "bad site entry: %s" % s
    assert thr["alert_confidence_min"] == 0.6
    assert thr["camera_event_max_age_seconds"] > 0
    print("sites: %d" % len(sites["sites"]))
    for s in sites["sites"]:
        print("  - %s (%s cameras)" % (s["id"], len(s["cameras"])))
    print("thresholds: alert_confidence_min=%s" % thr["alert_confidence_min"])
    print("config-check: OK")
    return True


def port_open(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1):
            return True
    except Exception:
        return False


def run_start():
    step("start")
    os.makedirs(RUNTIME, exist_ok=True)
    pids = {}
    for name, script, port, envkey in SERVICES:
        if port_open(port):
            print("%s already listening on %d, skipping" % (name, port))
            continue
        log_path = os.path.join(RUNTIME, "%s.log" % name)
        logf = open(log_path, "w")
        env = dict(os.environ)
        env[envkey] = str(port)
        proc = subprocess.Popen(
            [PYTHON, os.path.join(ROOT, script)],
            cwd=ROOT,
            stdout=logf,
            stderr=subprocess.STDOUT,
            env=env,
            start_new_session=True,
        )
        pids[name] = proc.pid
        with open(os.path.join(RUNTIME, "%s.pid" % name), "w") as f:
            f.write(str(proc.pid))
        print("started %s pid=%d port=%d" % (name, proc.pid, port))
    # wait for ports
    for name, script, port, envkey in SERVICES:
        for _ in range(20):
            if port_open(port):
                break
            time.sleep(0.25)
        else:
            print("ERROR: %s did not open port %d" % (name, port))
            return False
    print("start: OK")
    return True


def http_get(url, timeout=5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))
    except Exception as e:
        return 0, {"error": str(e)}


def run_health():
    step("health")
    ports = {"camera-feed": 8101, "shift-log": 8102, "model-endpoint": 8103}
    all_ok = True
    for name, port in ports.items():
        status, body = http_get("http://127.0.0.1:%d/health" % port, timeout=5)
        ok = status == 200 and body.get("status") == "ok"
        all_ok = all_ok and ok
        print("%s http://127.0.0.1:%d/health -> %d %s" % (name, port, status, body))
    if all_ok:
        print("health: OK")
    else:
        print("health: FAIL")
    return all_ok


def main():
    args = sys.argv[1:]
    if not args:
        args = ["deploy"]
    cmd = args[0]
    if cmd == "install":
        ok = run_install()
    elif cmd == "config-check":
        ok = run_config_check()
    elif cmd == "start":
        ok = run_start()
    elif cmd == "health":
        ok = run_health()
    elif cmd == "deploy":
        ok = run_install() and run_config_check() and run_start() and run_health()
    else:
        print("unknown command: %s" % cmd)
        ok = False
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
