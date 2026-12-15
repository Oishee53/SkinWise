# Build context is the repo root (see compose.yaml). The image version must match e2e/package.json.
FROM mcr.microsoft.com/playwright:v1.66.0-noble
WORKDIR /e2e
RUN chown pwuser:pwuser /e2e
USER pwuser
COPY --chown=pwuser:pwuser e2e/package.json e2e/package-lock.json ./
RUN npm ci
COPY --chown=pwuser:pwuser e2e/ ./
CMD ["npx", "playwright", "test"]
