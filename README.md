# t4-day07

Simulated client stack for FDAIPM Track 4, Day 7.
Client: a Kuwait fuel-retail group with 3 sites (anonymized, simulated for this exercise).
Stack: camera event feed, shift log, small model endpoint. This repo holds the deploy layer.

No cloud account and no API key are needed to run it. Everything runs on localhost.

## Quick start

    make deploy

## Targets

    make install        create the Python virtual environment
    make config-check   validate config files
    make start          start the 3 services
    make health         check all 3 health endpoints
    make deploy         install + config-check + start + health
    make e2e            run one end-to-end job (camera event in, alert out)
    make rollback       stop services and remove runtime state
    make clean          alias for rollback
