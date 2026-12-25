# Forward-Deploy Report

Client: Kuwait fuel-retail group, 3 sites (SITE-A, SITE-B, SITE-C).
Deploy: t4-day07, simulated client stack (camera event feed, shift log, small model endpoint).
Date: 2026-12-25.
Prepared for: Client Ops Director.

## What changed

Before this deploy, camera events, shift records and the model endpoint were separate pieces with no single way to start or check them. After this deploy, one command starts all three services and checks that they answer. The deploy layer is the only new code. The client's own systems are not replaced. The camera feed still receives events the same way. The shift log still stores shifts the same way. The model endpoint still scores events the same way. Nothing in the client's data flow changed except that it now has a repeatable start, a health check and a rollback.

What was added:

- Makefile with targets: install, config-check, start, health, deploy, e2e, rollback.
- Three local services: camera event feed (port 8101), shift log (port 8102), small model endpoint (port 8103).
- A config folder with the 3 sites and the alert threshold (0.60 confidence).
- An end-to-end job that takes one camera event to one alert.
- A rollback script that stops the services and removes runtime state.

Proof run on 2026-12-25: deploy completed, all 3 health checks returned 200, one end-to-end job produced one alert (score 0.92, spill event), rollback stopped all 3 services and the health check then returned connection refused. Logs are in logs/.

## The 3 numbers we watch for 14 days

1. Camera events received per day. Baseline from the proof run: 1 event in one job. Watch the daily count. A drop to zero means the camera feed stopped receiving or the site stopped sending.
2. Alerts produced per day. Baseline from the proof run: 1 alert from 1 spill event. Watch the daily count and the share of events that become alerts. A sudden rise means the threshold may be too low or a new kind of event is appearing.
3. Health checks passing. Baseline from the proof run: 3 of 3 services returned status ok. Watch this every hour. Any service below 3 of 3 means that service is down and needs a restart or rollback.

## What can break and the first sign of it

- A service process dies. First sign: its health endpoint stops answering or returns non-200. Run make health to see which one.
- Port conflict on 8101, 8102 or 8103. First sign: the start step prints an error and the port does not open. Check what else is using the port.
- Bad config file. First sign: config-check fails and prints which file. Fix the JSON and rerun.
- Python or venv missing. First sign: install step fails. Reinstall Python 3.11 or newer and rerun make install.
- Model scores everything as alert. First sign: the alert rate jumps far above the baseline. Check thresholds.json and the event kinds being sent.
- Disk fills with runtime logs. First sign: start or e2e fails to write files. Run rollback to clear runtime state, then redeploy.

## Handover to their team in 5 steps

1. Install: run make install once on the machine that will host the stack. It creates the Python environment. No internet is needed after this.
2. Check config: run make config-check. Confirm the 3 sites and the 0.60 threshold. Edit config/sites.json or config/thresholds.json if a site or threshold changes.
3. Start: run make deploy. Wait for the health line. All 3 services must show status ok.
4. Test: run make e2e. Confirm one alert is produced and written to logs/. Keep that log as the record of a working run.
5. Operate: each day run make health. If a service is down, run make rollback then make deploy. If a release is bad, run make rollback to return to the last clean state and redeploy the previous version.

## What this deploy does not cover

This deploy covers the local run layer only. It does not cover the following, and the client must plan for them separately.

- Real cameras. The camera feed service receives events that something else must send. This deploy does not connect to any camera, read any video stream, or do any image processing. The client still needs a camera integration or a gateway that posts events to port 8101.
- Real shift data. The shift log stores what is posted to it. This deploy does not read the client's roster, payroll or time clock. Someone must post shifts to port 8102.
- A real model. The model endpoint uses fixed rules, not a trained model. It will not learn from new data and will not improve with more examples. Replacing it with a trained model is a separate piece of work.
- Durability. All data is in memory. A restart clears events and shifts. There is no database and no backup in this deploy.
- Security. There is no login, no encryption and no access control. The services listen on localhost only. Exposing them to a network needs a reverse proxy and authentication added first.
- Monitoring and alerting to people. Health checks print to the screen. There is no email, no SMS and no dashboard. Someone must watch the output or wire it to their own monitoring.
- High availability. One machine, one process per service. If the machine goes down, the stack goes down. There is no failover.
- Cloud or remote deploy. This runs on one machine with no cloud account. Moving it to a server or cloud is a separate task.

Bottom line: this deploy proves the loop works end to end on one machine. It is a starting point for the client's team, not a finished product.
