"""ORM models for Loan Engine."""
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class SalesTeam(Base):
    __tablename__ = 'sales_teams'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    users: Mapped[list['User']] = relationship(back_populates='sales_team')
    runs: Mapped[list['PipelineRun']] = relationship(back_populates='sales_team')


class User(Base):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default='analyst', server_default='analyst')
    sales_team_id: Mapped[int | None] = mapped_column(ForeignKey('sales_teams.id'), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default='true')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    sales_team: Mapped[SalesTeam | None] = relationship(back_populates='users')


class PipelineRun(Base):
    __tablename__ = 'pipeline_runs'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(String(36), unique=True, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default='pending', server_default='pending')
    sales_team_id: Mapped[int | None] = mapped_column(ForeignKey('sales_teams.id'), nullable=True)
    total_loans: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default='0')
    total_balance: Mapped[float] = mapped_column(Float, nullable=False, default=0.0, server_default='0')
    exceptions_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default='0')
    run_weekday: Mapped[int | None] = mapped_column(Integer, nullable=True)
    run_weekday_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    pdate: Mapped[str | None] = mapped_column(String(20), nullable=True)
    last_phase: Mapped[str | None] = mapped_column(String(50), nullable=True)
    output_dir: Mapped[str | None] = mapped_column(String(500), nullable=True)
    input_dir: Mapped[str | None] = mapped_column(String(500), nullable=True)
    config_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    sales_team: Mapped[SalesTeam | None] = relationship(back_populates='runs')


class LoanException(Base):
    __tablename__ = 'loan_exceptions'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(ForeignKey('pipeline_runs.run_id'), index=True)
    seller_loan_number: Mapped[str] = mapped_column(String(100), index=True)
    exception_type: Mapped[str] = mapped_column(String(100), nullable=False)
    exception_category: Mapped[str] = mapped_column(String(100), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    rejection_criteria: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LoanFact(Base):
    __tablename__ = 'loan_facts'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(ForeignKey('pipeline_runs.run_id'), index=True)
    seller_loan_number: Mapped[str] = mapped_column(String(100), index=True)
    disposition: Mapped[str] = mapped_column(String(50), nullable=False)
    loan_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
