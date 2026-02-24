"""Idempotent seed data population."""
import asyncio

from sqlalchemy import select

from backend.database import async_session_factory
from backend.models import SalesTeam


DEFAULT_TEAMS = ['Alpha Team', 'Beta Team', 'Gamma Team']


async def seed_sales_teams() -> None:
    async with async_session_factory() as session:
        existing = {name for name, in (await session.execute(select(SalesTeam.name))).all()}
        for team_name in DEFAULT_TEAMS:
            if team_name not in existing:
                session.add(SalesTeam(name=team_name))
        await session.commit()


if __name__ == '__main__':
    asyncio.run(seed_sales_teams())
