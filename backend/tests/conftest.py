from typing import AsyncGenerator
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from app.core.database import AsyncSessionLocal, Base, async_engine
from app.domains.regulations.seed import seed_regulatory_prototype_data
from app.main import app


@pytest_asyncio.fixture(autouse=True)
async def init_test_db():
    """Ensure database schema is created and seeded before tests execute."""
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as session:
        await seed_regulatory_prototype_data(session)

    yield


@pytest_asyncio.fixture
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    """Test client for asynchronous API endpoint requests."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client
