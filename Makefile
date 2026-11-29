.PHONY: up down test lint format install

install:
	poetry install

up:
	docker compose up --build

down:
	docker compose down

test:
	poetry run pytest

lint:
	poetry run ruff check .
	poetry run ruff format --check .

format:
	poetry run ruff check --fix .
	poetry run ruff format .
