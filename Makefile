.PHONY: install dev-up dev-down lint typecheck test format

install:
	npm install

dev-up:
	docker compose up --build

dev-down:
	docker compose down

lint:
	npm run lint
	ruff check apps/api apps/worker packages/ai-engine

typecheck:
	npm run typecheck
	mypy apps/api/app apps/worker/worker packages/ai-engine/techaura_ai

test:
	npm run test:ts
	pytest

format:
	npm run format
	ruff format apps/api apps/worker packages/ai-engine
