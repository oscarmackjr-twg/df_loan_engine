"""Initial schema.

Revision ID: 001
Revises:
Create Date: 2026-02-20
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'sales_teams',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('name'),
    )

    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('username', sa.String(length=100), nullable=False),
        sa.Column('hashed_password', sa.String(length=255), nullable=False),
        sa.Column('full_name', sa.String(length=255), nullable=True),
        sa.Column('role', sa.String(length=20), nullable=False, server_default='analyst'),
        sa.Column('sales_team_id', sa.Integer(), sa.ForeignKey('sales_teams.id'), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=True)
    op.create_index(op.f('ix_users_username'), 'users', ['username'], unique=True)

    op.create_table(
        'pipeline_runs',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('run_id', sa.String(length=36), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='pending'),
        sa.Column('sales_team_id', sa.Integer(), sa.ForeignKey('sales_teams.id'), nullable=True),
        sa.Column('total_loans', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('total_balance', sa.Float(), nullable=False, server_default='0'),
        sa.Column('exceptions_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('run_weekday', sa.Integer(), nullable=True),
        sa.Column('run_weekday_name', sa.String(length=20), nullable=True),
        sa.Column('pdate', sa.String(length=20), nullable=True),
        sa.Column('last_phase', sa.String(length=50), nullable=True),
        sa.Column('output_dir', sa.String(length=500), nullable=True),
        sa.Column('input_dir', sa.String(length=500), nullable=True),
        sa.Column('config_json', sa.JSON(), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index(op.f('ix_pipeline_runs_run_id'), 'pipeline_runs', ['run_id'], unique=True)

    op.create_table(
        'loan_exceptions',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('run_id', sa.String(length=36), sa.ForeignKey('pipeline_runs.run_id'), nullable=False),
        sa.Column('seller_loan_number', sa.String(length=100), nullable=False),
        sa.Column('exception_type', sa.String(length=100), nullable=False),
        sa.Column('exception_category', sa.String(length=100), nullable=False),
        sa.Column('severity', sa.String(length=20), nullable=False),
        sa.Column('message', sa.Text(), nullable=True),
        sa.Column('rejection_criteria', sa.String(length=200), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index(op.f('ix_loan_exceptions_run_id'), 'loan_exceptions', ['run_id'], unique=False)
    op.create_index(op.f('ix_loan_exceptions_seller_loan_number'), 'loan_exceptions', ['seller_loan_number'], unique=False)

    op.create_table(
        'loan_facts',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('run_id', sa.String(length=36), sa.ForeignKey('pipeline_runs.run_id'), nullable=False),
        sa.Column('seller_loan_number', sa.String(length=100), nullable=False),
        sa.Column('disposition', sa.String(length=50), nullable=False),
        sa.Column('loan_data', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index(op.f('ix_loan_facts_run_id'), 'loan_facts', ['run_id'], unique=False)
    op.create_index(op.f('ix_loan_facts_seller_loan_number'), 'loan_facts', ['seller_loan_number'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_loan_facts_seller_loan_number'), table_name='loan_facts')
    op.drop_index(op.f('ix_loan_facts_run_id'), table_name='loan_facts')
    op.drop_table('loan_facts')
    op.drop_index(op.f('ix_loan_exceptions_seller_loan_number'), table_name='loan_exceptions')
    op.drop_index(op.f('ix_loan_exceptions_run_id'), table_name='loan_exceptions')
    op.drop_table('loan_exceptions')
    op.drop_index(op.f('ix_pipeline_runs_run_id'), table_name='pipeline_runs')
    op.drop_table('pipeline_runs')
    op.drop_index(op.f('ix_users_username'), table_name='users')
    op.drop_index(op.f('ix_users_email'), table_name='users')
    op.drop_table('users')
    op.drop_table('sales_teams')
