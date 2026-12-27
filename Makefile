SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c

COMPOSE := docker compose
TEST := POSTGRES_DB=skinwise_test docker compose -p skinwise-test --profile test
# The shell values below beat .env, so the browser test fails if compose.e2e.yaml stops forcing fake.
E2E := LLM_PROVIDER=claude PRODUCT_SOURCE=skinnora ANTHROPIC_API_KEY=not-a-real-key docker compose -p skinwise-e2e -f compose.yaml -f compose.e2e.yaml --profile e2e
OPENAPI := python -c 'import json; from app.main import create_app; print(json.dumps(create_app().openapi()))'
RUN_TOOL := $(TEST) run --rm --no-deps -T

.PHONY: up down logs shell reset test types e2e seed exam

up:
	$(COMPOSE) up --build --detach --wait

down:
	$(COMPOSE) down

logs:
	$(COMPOSE) logs --follow

shell:
	$(COMPOSE) exec api bash

# Deletes your local data.
reset:
	$(COMPOSE) down --volumes

test:
	trap '$(TEST) down --volumes' EXIT; \
	$(TEST) build api-test web-test; \
	$(TEST) run --rm api-test; \
	$(TEST) run --rm web-test; \
	$(RUN_TOOL) api-test $(OPENAPI) | $(RUN_TOOL) web-test npm run --silent check:types

# Reloads the catalogue: the labelled sample data, or Skinnora with PRODUCT_SOURCE=skinnora.
seed:
	$(COMPOSE) exec api python -m app.seed

# 25 fixed questions to the real AI, with a score. About 60 of Groq's 100 free calls a day.
# Some of them: make exam ONLY=1,5-7
exam:
	$(COMPOSE) exec -T api python -u -m app.exam "$(ONLY)"

# Rewrites frontend/src/api/schema.d.ts from the API.
types:
	$(TEST) build api-test web-test
	$(RUN_TOOL) api-test $(OPENAPI) | $(RUN_TOOL) -v ./frontend/src:/app/src web-test npm run --silent gen:types

e2e:
	trap '$(E2E) down --volumes' EXIT; \
	$(E2E) up --build --detach --wait web; \
	$(E2E) run --rm --build e2e
