import pytest_asyncio
from app.shared.db import engine


@pytest_asyncio.fixture(autouse=True)
async def dispose_db_pool_between_tests():
    """Prevent asyncpg pooled connections from crossing function-scoped pytest event loops."""
    yield
    await engine.dispose()
