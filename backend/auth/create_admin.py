import asyncio
import os

from sqlalchemy import select

from backend.auth.security import hash_password
from backend.database import async_session_factory
from backend.models import User


async def ensure_admin_user() -> None:
    admin_username = os.getenv('ADMIN_USERNAME', 'admin')
    admin_email = os.getenv('ADMIN_EMAIL', 'admin@loan-engine.example.com')
    admin_password = os.getenv('ADMIN_PASSWORD', 'adminpass')
    admin_full_name = os.getenv('ADMIN_FULL_NAME', 'Administrator')

    async with async_session_factory() as session:
        existing = (await session.execute(select(User).where(User.username == admin_username))).scalar_one_or_none()
        if existing:
            existing.email = admin_email
            existing.hashed_password = hash_password(admin_password)
            existing.full_name = admin_full_name
            existing.role = 'admin'
            existing.is_active = True
        else:
            admin = User(
                email=admin_email,
                username=admin_username,
                hashed_password=hash_password(admin_password),
                full_name=admin_full_name,
                role='admin',
                is_active=True,
            )
            session.add(admin)
        await session.commit()


if __name__ == '__main__':
    asyncio.run(ensure_admin_user())
