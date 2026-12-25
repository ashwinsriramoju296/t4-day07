#!/usr/bin/env bash
set -u
cd "$(dirname "$0")"
echo "== rollback =="
# Stop services using saved PIDs
for name in camera-feed shift-log model-endpoint; do
  pidfile=".runtime/${name}.pid"
  if [ -f "$pidfile" ]; then
    pid=$(cat "$pidfile" 2>/dev/null || true)
    if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
      kill "$pid" 2>/dev/null || true
      echo "stopped $name pid=$pid"
    else
      echo "$name not running (pid=$pid)"
    fi
    rm -f "$pidfile"
  else
    echo "no pid file for $name"
  fi
done
# Also kill any stray service processes by script name
pkill -f "services/camera_feed.py" 2>/dev/null || true
pkill -f "services/shift_log.py" 2>/dev/null || true
pkill -f "services/model_endpoint.py" 2>/dev/null || true
# Remove runtime state (PIDs, logs, generated DBs) but keep committed logs in logs/
rm -rf .runtime
echo "removed .runtime"
echo "rollback: OK"
