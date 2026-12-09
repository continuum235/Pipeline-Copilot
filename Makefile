PYTHON ?= python3.12
IMAGE ?= task-tracker-api

.PHONY: install lint test build up down

install:
	$(PYTHON) -m pip install -r requirements.txt

lint:
	ruff check .

test:
	pytest

build:
	docker build -t $(IMAGE) .

up:
	docker compose up --build

down:
	docker compose down
