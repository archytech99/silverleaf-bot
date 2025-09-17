# Makefile for SilverLeaf Bot Deployment
SERVICE_NAME = silverleaf-bot
VBIN = .venv/bin
PYTHON = ${VBIN}/python

.PHONY: start stop restart status logs update deploy check

start:
	sudo systemctl start $(SERVICE_NAME)

stop:
	sudo systemctl stop $(SERVICE_NAME)

restart:
	sudo systemctl restart $(SERVICE_NAME)

status:
	sudo systemctl status $(SERVICE_NAME)

logs:
	sudo journalctl -u $(SERVICE_NAME) -f

check:
	$(PYTHON) -m py_compile silverleaf-bot.py

update:
#	git pull origin main
#	. ${VBIN}/activate && pip install -r requirements.txt || true
	. ${VBIN}/activate || true

deploy: stop update check start status
