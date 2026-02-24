alembic upgrade head
python -m backend.auth.create_admin
python -m backend.seed_data
