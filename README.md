# Loan Engine

Phase 0 scaffold for the Loan Engine platform.

## Quick Start

1. Install Python dependencies:
   pip install -e ".[dev]"
2. Copy environment file:
   cp .env.example .env
3. Initialize DB:
   powershell -ExecutionPolicy Bypass -File scripts/init-db.ps1
4. Start backend:
   uvicorn backend.api.main:app --reload --port 8000
5. Start frontend:
   cd frontend && npm install && npm run dev

## Health Endpoints

- `GET /health`
- `GET /health/ready`

## Structure

- `backend/` FastAPI app and domain modules
- `frontend/` React + Vite app
- `deploy/` Docker assets
- `terraform/` AWS IaC modules
- `alembic/` database migration assets
