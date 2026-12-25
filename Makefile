PYTHON ?= python3
DEPLOY = $(PYTHON) deploy/deploy.py

.PHONY: install config-check start health deploy e2e rollback clean

install:
	$(DEPLOY) install

config-check:
	$(DEPLOY) config-check

start:
	$(DEPLOY) start

health:
	$(DEPLOY) health

deploy:
	$(DEPLOY) deploy

e2e:
	$(PYTHON) e2e/run_job.py

rollback:
	bash rollback.sh

clean: rollback
