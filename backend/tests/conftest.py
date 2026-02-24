import os
import csv
import io
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest_asyncio
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")

from backend.api.dependencies import get_storage
from backend.api.main import app
from backend.auth.security import create_access_token, hash_password
from backend.database import Base, get_db
from backend.models import LoanException, LoanFact, PipelineRun, SalesTeam, User
from backend.storage.local import LocalStorage

TEST_DATABASE_URL = 'sqlite+aiosqlite:///:memory:'


@pytest_asyncio.fixture(scope='session')
async def test_engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def test_db(test_engine):
    session_factory = async_sessionmaker(test_engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def async_client(test_engine):
    session_factory = async_sessionmaker(test_engine, expire_on_commit=False)

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url='http://test') as client:
        yield client
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def admin_user(test_db):
    existing = (await test_db.execute(select(User).where(User.username == 'admin'))).scalar_one_or_none()
    if existing:
        return existing
    user = User(
        email='admin@test.com',
        username='admin',
        hashed_password=hash_password('adminpass'),
        full_name='Test Admin',
        role='admin',
        is_active=True,
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest_asyncio.fixture
def admin_token(admin_user):
    return create_access_token(data={'sub': admin_user.username})


@pytest_asyncio.fixture
async def analyst_user(test_db):
    existing = (await test_db.execute(select(User).where(User.username == 'analyst'))).scalar_one_or_none()
    if existing:
        return existing
    user = User(
        email='analyst@test.com',
        username='analyst',
        hashed_password=hash_password('analystpass'),
        full_name='Test Analyst',
        role='analyst',
        is_active=True,
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest_asyncio.fixture
def analyst_token(analyst_user):
    return create_access_token(data={'sub': analyst_user.username})


@pytest_asyncio.fixture
async def sample_sales_team(test_db) -> SalesTeam:
    existing = (await test_db.execute(select(SalesTeam).where(SalesTeam.name == "Integration Test Team"))).scalar_one_or_none()
    if existing:
        return existing
    team = SalesTeam(name="Integration Test Team")
    test_db.add(team)
    await test_db.commit()
    await test_db.refresh(team)
    return team


@pytest_asyncio.fixture
async def sales_team_user(test_db, sample_sales_team) -> User:
    existing = (await test_db.execute(select(User).where(User.username == 'salesteamuser'))).scalar_one_or_none()
    if existing:
        return existing
    user = User(
        email="salesteam@test.com",
        username="salesteamuser",
        hashed_password=hash_password("salespass"),
        full_name="Sales Team User",
        role="sales_team",
        sales_team_id=sample_sales_team.id,
        is_active=True,
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest_asyncio.fixture
def sales_team_token(sales_team_user) -> str:
    return create_access_token(data={"sub": sales_team_user.username})


@pytest_asyncio.fixture
async def sample_run_completed(test_db) -> PipelineRun:
    run = (await test_db.execute(select(PipelineRun).where(PipelineRun.run_id == "completed-run-001"))).scalar_one_or_none()
    if run:
        return run
    run = PipelineRun(
        run_id="completed-run-001",
        status="completed",
        total_loans=100,
        total_balance=15_000_000.0,
        exceptions_count=12,
        run_weekday=2,
        run_weekday_name="Wednesday",
        pdate="2026-02-20",
        last_phase="archive",
        output_dir="outputs/completed-run-001",
        started_at=datetime.now(timezone.utc) - timedelta(minutes=5),
        completed_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
    )
    test_db.add(run)
    await test_db.commit()
    await test_db.refresh(run)
    return run


@pytest_asyncio.fixture
async def sample_run_failed(test_db) -> PipelineRun:
    run = (await test_db.execute(select(PipelineRun).where(PipelineRun.run_id == "failed-run-001"))).scalar_one_or_none()
    if run:
        return run
    run = PipelineRun(
        run_id="failed-run-001",
        status="failed",
        total_loans=50,
        total_balance=7_500_000.0,
        exceptions_count=0,
        last_phase="failed:eligibility",
        started_at=datetime.now(timezone.utc) - timedelta(minutes=2),
        completed_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
    )
    test_db.add(run)
    await test_db.commit()
    await test_db.refresh(run)
    return run


@pytest_asyncio.fixture
async def sample_run_pending(test_db) -> PipelineRun:
    run = (await test_db.execute(select(PipelineRun).where(PipelineRun.run_id == "pending-run-001"))).scalar_one_or_none()
    if run:
        return run
    run = PipelineRun(
        run_id="pending-run-001",
        status="pending",
        total_loans=0,
        total_balance=0.0,
        exceptions_count=0,
        created_at=datetime.now(timezone.utc),
    )
    test_db.add(run)
    await test_db.commit()
    await test_db.refresh(run)
    return run


@pytest_asyncio.fixture
async def populated_run(test_db, sample_run_completed) -> dict:
    run = sample_run_completed
    existing_excs = (await test_db.execute(select(LoanException).where(LoanException.run_id == run.run_id))).scalars().all()
    if existing_excs:
        existing_facts = (await test_db.execute(select(LoanFact).where(LoanFact.run_id == run.run_id))).scalars().all()
        return {"run": run, "exceptions": existing_excs, "facts": existing_facts}

    exceptions = []
    for i in range(12):
        exc = LoanException(
            run_id=run.run_id,
            seller_loan_number=f"LOAN-{i:04d}",
            exception_type="ltv_ratio" if i % 3 == 0 else ("credit_score" if i % 3 == 1 else "missing_field"),
            exception_category="credit" if i % 2 == 0 else "data_quality",
            severity="hard" if i % 4 == 0 else "soft",
            message=f"Test exception message {i}",
            rejection_criteria=f"notebook.rule_{i}",
            created_at=datetime.now(timezone.utc),
        )
        exceptions.append(exc)
    test_db.add_all(exceptions)

    facts = []
    dispositions = ["to_purchase"] * 70 + ["rejected"] * 20 + ["projected"] * 10
    for i, disp in enumerate(dispositions):
        fact = LoanFact(
            run_id=run.run_id,
            seller_loan_number=f"LOAN-{i:04d}",
            disposition=disp,
            loan_data={
                "seller_loan_number": f"LOAN-{i:04d}",
                "loan_amount": 150_000 + (i * 1000),
                "note_rate": 6.5 + (i * 0.01),
                "ltv_ratio": 75.0 + (i * 0.1),
                "dti_ratio": 35.0 + (i * 0.05),
                "credit_score": 700 + i,
                "property_type": "sfr",
                "occupancy_status": "primary",
                "loan_purpose": "purchase",
                "purchase_price": 200_000 + (i * 1000),
                "appraisal_value": 210_000 + (i * 1000),
            },
            created_at=datetime.now(timezone.utc),
        )
        facts.append(fact)
    test_db.add_all(facts)
    await test_db.commit()
    return {"run": run, "exceptions": exceptions, "facts": facts}


@pytest_asyncio.fixture
async def multiple_runs(test_db, sample_sales_team) -> list[PipelineRun]:
    rows = (await test_db.execute(select(PipelineRun).where(PipelineRun.run_id.like("multi-run-%")))).scalars().all()
    if rows:
        return rows
    runs = []
    statuses = ["completed"] * 5 + ["failed"] * 2 + ["running"] + ["pending"] * 2
    for i, status in enumerate(statuses):
        run = PipelineRun(
            run_id=f"multi-run-{i:03d}",
            status=status,
            sales_team_id=sample_sales_team.id if i % 2 == 0 else None,
            total_loans=50 + (i * 10),
            total_balance=5_000_000.0 + (i * 1_000_000),
            exceptions_count=i * 2,
            run_weekday=i % 7,
            run_weekday_name=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"][i % 7],
            pdate=f"2026-02-{10 + i:02d}",
            last_phase="archive" if status == "completed" else "eligibility",
            created_at=datetime.now(timezone.utc) - timedelta(hours=i),
        )
        runs.append(run)
    test_db.add_all(runs)
    await test_db.commit()
    return runs


@pytest.fixture
def sample_loan_tape_csv() -> bytes:
    buffer = io.StringIO()
    writer = csv.DictWriter(
        buffer,
        fieldnames=[
            "seller_loan_number",
            "loan_amount",
            "note_rate",
            "ltv_ratio",
            "dti_ratio",
            "credit_score",
            "property_type",
            "occupancy_status",
            "loan_purpose",
            "purchase_price",
            "appraisal_value",
        ],
    )
    writer.writeheader()
    for i in range(20):
        writer.writerow(
            {
                "seller_loan_number": f"TAPE-{i:04d}",
                "loan_amount": 200_000 + (i * 10_000),
                "note_rate": 6.0 + (i * 0.1),
                "ltv_ratio": 70.0 + (i * 0.5),
                "dti_ratio": 30.0 + (i * 0.3),
                "credit_score": 680 + (i * 5),
                "property_type": "sfr",
                "occupancy_status": "primary",
                "loan_purpose": "purchase",
                "purchase_price": 250_000 + (i * 10_000),
                "appraisal_value": 260_000 + (i * 10_000),
            }
        )
    return buffer.getvalue().encode("utf-8")


@pytest.fixture
def temp_storage() -> LocalStorage:
    base_dir = Path("backend/tests") / f"storage-phase6-{uuid4().hex}"
    base_dir.mkdir(parents=True, exist_ok=False)
    storage = LocalStorage(base_path=str(base_dir))
    try:
        yield storage
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


@pytest.fixture
def override_storage(temp_storage):
    app.dependency_overrides[get_storage] = lambda: temp_storage
    yield temp_storage
    app.dependency_overrides.pop(get_storage, None)
