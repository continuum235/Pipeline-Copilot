PYTHON ?= python3.12
IMAGE ?= task-tracker-api

.PHONY: install frontend-install frontend-build lint test build up down

install:
	$(PYTHON) -m pip install -r requirements.txt

frontend-install:
	cd frontend && npm install

frontend-build:
	cd frontend && npm run build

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
