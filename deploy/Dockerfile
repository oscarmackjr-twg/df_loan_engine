# Stage 1: build frontend assets
FROM node:20-bookworm-slim AS frontend-build
ARG NPM_STRICT_SSL=false
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN set -eux; \
    npm config set fund false; \
    npm config set audit false; \
    npm config set update-notifier false; \
    npm config set strict-ssl "${NPM_STRICT_SSL}"; \
    i=0; \
    until [ "$i" -ge 3 ]; do \
      npm ci --include=dev --no-audit --no-fund || true; \
      if [ -f node_modules/vite/bin/vite.js ]; then \
        break; \
      fi; \
      npm install --include=dev --no-audit --no-fund || true; \
      if [ -f node_modules/vite/bin/vite.js ]; then \
        break; \
      fi; \
      i=$((i + 1)); \
      echo "npm ci attempt $i failed; retrying..."; \
      find /root/.npm/_logs -type f -name "*.log" -exec tail -n 50 {} \; || true; \
      rm -rf node_modules; \
      sleep 5; \
    done; \
    test -f node_modules/vite/bin/vite.js
COPY frontend/ ./
RUN npm run build

# Stage 2: production Python runtime
FROM python:3.11-slim
ARG PIP_TRUSTED_HOSTS="pypi.org files.pythonhosted.org"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN set -eux; \
    pip install --upgrade pip --trusted-host pypi.org --trusted-host files.pythonhosted.org; \
    pip install -r requirements.txt --trusted-host pypi.org --trusted-host files.pythonhosted.org

COPY backend/ ./backend/
COPY alembic/ ./alembic/
COPY alembic.ini ./
COPY deploy/entrypoint.sh ./entrypoint.sh
COPY --from=frontend-build /app/frontend/dist ./frontend/dist

RUN addgroup --system app && adduser --system --ingroup app app \
    && chown -R app:app /app \
    && chmod +x /app/entrypoint.sh

USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

ENTRYPOINT ["/app/entrypoint.sh"]
