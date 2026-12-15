# Build context is the repo root (see compose.yaml).
FROM node:22-slim AS base
WORKDIR /app
RUN chown node:node /app
USER node

FROM base AS deps
COPY --chown=node:node frontend/package.json frontend/package-lock.json ./
RUN npm ci

FROM deps AS dev
COPY --chown=node:node frontend/ ./
CMD ["npm", "run", "dev"]

FROM deps AS test
COPY --chown=node:node frontend/ ./
CMD ["npm", "run", "check"]
