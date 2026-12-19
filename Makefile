.PHONY: dev gateway test build lint typecheck compose mcp eval
dev:
	pnpm dev
gateway:
	uvicorn agents.api:app --port 8080
test:
	python -m unittest discover -s tests -v
	pnpm test
build:
	pnpm build
lint:
	ruff check agents inference training tests
typecheck:
	pnpm typecheck
compose:
	docker compose up --build
mcp:
	python -m agents.mcp.server
eval:
	python -m training.eval.run_evals --input "$(INPUT)" --output "$(OUTPUT)"
