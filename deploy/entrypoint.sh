#!/bin/sh
set -e

echo "=== Loan Engine container startup ==="
echo "ENVIRONMENT: ${ENVIRONMENT:-unknown}"

# Ensure console-script entrypoints (alembic/uvicorn) can import /app modules.
export PYTHONPATH="/app${PYTHONPATH:+:$PYTHONPATH}"

if [ -n "${DATABASE_URL:-}" ] && [ -z "${DATABASE_URL_SYNC:-}" ]; then
  DATABASE_URL_SYNC=$(echo "$DATABASE_URL" | sed 's/+asyncpg//')
  export DATABASE_URL_SYNC
fi

MIGRATION_ATTEMPTS="${MIGRATION_ATTEMPTS:-10}"
MIGRATION_DELAY_SECONDS="${MIGRATION_DELAY_SECONDS:-5}"

attempt=1
until [ "$attempt" -gt "$MIGRATION_ATTEMPTS" ]
do
  echo "Running migrations (attempt $attempt/$MIGRATION_ATTEMPTS)..."
  if alembic upgrade head; then
    echo "Migrations applied successfully."
    break
  fi

  if [ "$attempt" -eq "$MIGRATION_ATTEMPTS" ]; then
    echo "Migration failed after $MIGRATION_ATTEMPTS attempts."
    exit 1
  fi

  echo "Migration failed, retrying in ${MIGRATION_DELAY_SECONDS}s..."
  sleep "$MIGRATION_DELAY_SECONDS"
  attempt=$((attempt + 1))
done

python -m backend.auth.create_admin || true
python -m backend.seed_data || true

exec uvicorn backend.api.main:app \
  --host 0.0.0.0 \
  --port 8000 \
  --workers "${WEB_CONCURRENCY:-1}" \
  --log-level info \
  --access-log \
  --proxy-headers \
  --forwarded-allow-ips='*'
