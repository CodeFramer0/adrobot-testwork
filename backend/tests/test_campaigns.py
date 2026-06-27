import pytest


@pytest.mark.asyncio
async def test_create_campaign(client):
    resp = await client.post("/api/campaigns", json={
        "name": "My Campaign",
        "geo": ["AU", "MX"],
        "offer_id": 3001,
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["campaign_id"] == 2001
    assert data["campaign_name"] == "New Campaign"
    assert data["flow1_id"] == 6001
    assert data["flow2_id"] == 6002
    assert "campaign_url" in data


@pytest.mark.asyncio
async def test_create_campaign_missing_fields(client):
    resp = await client.post("/api/campaigns", json={"name": "X"})
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_create_campaign_empty_geo(client):
    resp = await client.post("/api/campaigns", json={
        "name": "X",
        "geo": [],
        "offer_id": 3001,
    })
    assert resp.status_code == 400
