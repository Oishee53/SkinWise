# Build context is the repo root (see compose.yaml).
FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /srv
RUN useradd --uid 1000 --create-home app

FROM base AS deps
COPY backend/pyproject.toml ./
RUN pip install .

FROM deps AS dev
COPY backend/ ./
USER app
# The labelled sample catalogue is reloaded on each start so its dates stay current.
CMD ["sh", "-c", "alembic upgrade head && if [ \"$PRODUCT_SOURCE\" = fake ]; then python -m app.seed; fi && exec uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000 --reload --reload-dir app"]

FROM deps AS test
RUN pip install ".[test]"
COPY backend/ ./
USER app
CMD ["sh", "-c", "ruff check --no-cache . && ruff format --no-cache --check . && mypy --cache-dir=/dev/null && alembic upgrade head && pytest -p no:cacheprovider"]
