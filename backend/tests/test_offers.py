import pytest


@pytest.mark.asyncio
async def test_search_offers_all(client):
    resp = await client.get("/api/offers/search")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 3
    names = [o["name"] for o in data]
    assert "Archived Offer" not in names


@pytest.mark.asyncio
async def test_search_offers_by_query(client):
    resp = await client.get("/api/offers/search", params={"q": "alpha"})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["name"] == "Offer Alpha"


@pytest.mark.asyncio
async def test_search_offers_by_id(client):
    resp = await client.get("/api/offers/search", params={"q": "3002"})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["id"] == 3002


@pytest.mark.asyncio
async def test_search_offers_no_match(client):
    resp = await client.get("/api/offers/search", params={"q": "nonexistent"})
    assert resp.status_code == 200
    assert resp.json() == []
