import os

os.environ["APP_DATABASE_URL"] = "sqlite+aiosqlite:///./test.db"

import asyncio
from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database import Base, get_db, get_engine, get_session_factory
from app.main import app

get_engine.cache_clear()
get_session_factory.cache_clear()

TEST_DB_URL = "sqlite+aiosqlite:///./test.db"
engine = create_async_engine(TEST_DB_URL)
TestSession = async_sessionmaker(engine, expire_on_commit=False)


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
    async with TestSession() as session:
        yield session


app.dependency_overrides[get_db] = override_get_db


MOCK_CAMPAIGNS = [
    {
        "id": 1001,
        "name": "Test Campaign",
        "alias": "test-campaign-abc",
        "state": "active",
        "group": "FORTESTS",
        "domain": "https://in.posdk.xyz/",
    },
    {
        "id": 1002,
        "name": "Another Campaign",
        "state": "active",
        "group": "FORTESTS",
        "domain": "https://in.posdk.xyz/",
    },
]

MOCK_STREAMS = [
    {
        "id": 5001,
        "type": "regular",
        "name": "AU → Google",
        "campaign_id": 1001,
        "position": 1,
        "state": "active",
        "action_type": "http",
        "action_payload": "https://www.google.com/",
        "schema": "redirect",
        "collect_clicks": True,
        "filter_or": False,
        "weight": 0,
        "filters": [
            {"id": 1, "stream_id": 5001, "name": "country", "mode": "accept", "payload": ["AU"]}
        ],
        "triggers": [],
        "landings": [],
        "offers": [],
    },
    {
        "id": 5002,
        "type": "regular",
        "name": "Offer fallback",
        "campaign_id": 1001,
        "position": 2,
        "state": "active",
        "action_type": "http",
        "action_payload": "",
        "schema": "landings",
        "collect_clicks": True,
        "filter_or": False,
        "weight": 0,
        "filters": [],
        "triggers": [],
        "landings": [],
        "offers": [
            {"id": 9001, "stream_id": 5002, "offer_id": 3001, "state": "active", "share": 50},
            {"id": 9002, "stream_id": 5002, "offer_id": 3002, "state": "active", "share": 50},
        ],
    },
]

MOCK_OFFERS = [
    {"id": 3001, "name": "Offer Alpha", "state": "active", "group": "Group A", "preview_path": ""},
    {"id": 3002, "name": "Offer Beta", "state": "active", "group": "Group A", "preview_path": ""},
    {"id": 3003, "name": "Offer Gamma", "state": "active", "group": "Group B", "preview_path": ""},
    {"id": 3004, "name": "Archived Offer", "state": "deleted", "group": "Group A", "preview_path": ""},
]


def make_keitaro_mock():
    mock = AsyncMock()
    mock.list_campaigns.return_value = MOCK_CAMPAIGNS
    mock.get_campaign.return_value = MOCK_CAMPAIGNS[0]
    mock.create_campaign.return_value = {
        "id": 2001,
        "name": "New Campaign",
        "alias": "new-campaign-xyz",
        "domain": "https://in.posdk.xyz/",
    }
    mock.get_streams.return_value = MOCK_STREAMS
    mock.create_stream.side_effect = [
        {"id": 6001, "name": "AU → Google"},
        {"id": 6002, "name": "Offer fallback"},
    ]
    mock.update_stream.return_value = {"id": 5002, "name": "Offer fallback"}
    mock.list_offers.return_value = MOCK_OFFERS
    mock.get_offer.side_effect = lambda oid: next(
        (o for o in MOCK_OFFERS if o["id"] == oid),
        {"id": oid, "name": f"Offer #{oid}"},
    )
    return mock


@pytest_asyncio.fixture
async def client():
    mock = make_keitaro_mock()
    with (
        patch("app.domain.services.keitaro", mock),
        patch("app.presentation.routers.offers.keitaro", mock),
        patch("app.presentation.routers.editor.keitaro", mock),
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as c:
            yield c
