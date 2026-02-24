from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

import backend.models  # noqa: F401
from backend.api.files import router as file_router
from backend.api.routes import router as api_router
from backend.auth.routes import router as auth_router
from backend.config import get_settings
from backend.database import Base, check_db_connection, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    if settings.ENVIRONMENT == 'development':
        try:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
        except Exception:
            # Keep API booting in dev when DB is temporarily unavailable.
            pass
    yield
    await engine.dispose()


app = FastAPI(
    title='Loan Engine API',
    description='API for processing loans for structured finance products',
    version='1.0.0',
    lifespan=lifespan,
)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

app.include_router(auth_router, prefix='/api/auth', tags=['authentication'])
app.include_router(api_router, prefix='/api', tags=['api'])
app.include_router(file_router, prefix='/api/files', tags=['files'])

frontend_dist = Path(__file__).parent.parent.parent / 'frontend' / 'dist'
if frontend_dist.is_dir():
    assets_dir = frontend_dist / 'assets'
    if assets_dir.is_dir():
        app.mount('/assets', StaticFiles(directory=assets_dir), name='assets')


@app.get('/')
async def root():
    index_file = frontend_dist / 'index.html' if frontend_dist.is_dir() else None
    if index_file and index_file.exists():
        return HTMLResponse(index_file.read_text(encoding='utf-8'))
    return {'message': 'Loan Engine API', 'docs': '/docs'}


@app.get('/health')
async def health_check():
    return {'status': 'ok', 'timestamp': datetime.now(timezone.utc).isoformat()}


@app.get('/health/ready')
async def health_ready():
    db_ok = await check_db_connection()
    status_code = 200 if db_ok else 503
    return JSONResponse(
        status_code=status_code,
        content={
            'status': 'ready' if db_ok else 'unavailable',
            'database': 'connected' if db_ok else 'disconnected',
            'timestamp': datetime.now(timezone.utc).isoformat(),
        },
    )
