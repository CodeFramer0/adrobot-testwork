import pytest


@pytest.mark.asyncio
async def test_list_campaigns(client):
    resp = await client.get("/api/editor/campaigns")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    assert data[0]["name"] == "Test Campaign"


@pytest.mark.asyncio
async def test_fetch_streams(client):
    resp = await client.get("/api/editor/campaigns/1001/streams")
    assert resp.status_code == 200
    data = resp.json()
    assert data["campaign_id"] == 1001
    assert len(data["streams"]) == 2

    geo_stream = data["streams"][0]
    assert geo_stream["has_offers"] is False
    assert geo_stream["stream_name"] == "AU → Google"

    offer_stream = data["streams"][1]
    assert offer_stream["has_offers"] is True
    assert len(offer_stream["offers"]) == 2
    assert offer_stream["is_dirty"] is False


@pytest.mark.asyncio
async def test_fetch_streams_offers_have_correct_shares(client):
    resp = await client.get("/api/editor/campaigns/1001/streams")
    offers = resp.json()["streams"][1]["offers"]
    shares = [o["share"] for o in offers]
    assert sum(shares) == 100


@pytest.mark.asyncio
async def test_add_offer(client):
    await client.get("/api/editor/campaigns/1001/streams")

    resp = await client.post("/api/editor/streams/5002/offers", json={"offer_id": 3003})
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_dirty"] is True
    assert len(data["offers"]) == 3

    active = [o for o in data["offers"] if o["state"] == "active"]
    shares = [o["share"] for o in active]
    assert sum(shares) == 100
    assert all(s > 0 for s in shares)


@pytest.mark.asyncio
async def test_add_duplicate_offer(client):
    await client.get("/api/editor/campaigns/1001/streams")

    resp = await client.post("/api/editor/streams/5002/offers", json={"offer_id": 3001})
    assert resp.status_code == 200
    data = resp.json()
    assert len([o for o in data["offers"] if o["offer_id"] == 3001]) == 1


@pytest.mark.asyncio
async def test_remove_offer(client):
    await client.get("/api/editor/campaigns/1001/streams")

    resp = await client.delete("/api/editor/streams/5002/offers/3001")
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_dirty"] is True

    removed = [o for o in data["offers"] if o["offer_id"] == 3001][0]
    assert removed["state"] == "removed"
    assert removed["share"] == 0

    active = [o for o in data["offers"] if o["state"] == "active"]
    assert sum(o["share"] for o in active) == 100


@pytest.mark.asyncio
async def test_restore_offer(client):
    await client.get("/api/editor/campaigns/1001/streams")
    await client.delete("/api/editor/streams/5002/offers/3001")

    resp = await client.post("/api/editor/streams/5002/offers/3001/restore")
    assert resp.status_code == 200
    data = resp.json()

    restored = [o for o in data["offers"] if o["offer_id"] == 3001][0]
    assert restored["state"] == "active"
    assert restored["share"] > 0

    active = [o for o in data["offers"] if o["state"] == "active"]
    assert sum(o["share"] for o in active) == 100


@pytest.mark.asyncio
async def test_remove_nonexistent_offer(client):
    await client.get("/api/editor/campaigns/1001/streams")

    resp = await client.delete("/api/editor/streams/5002/offers/9999")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_pin_weight(client):
    await client.get("/api/editor/campaigns/1001/streams")

    resp = await client.put("/api/editor/streams/5002/offers/3001", json={"share": 70})
    assert resp.status_code == 200
    data = resp.json()

    pinned = [o for o in data["offers"] if o["offer_id"] == 3001][0]
    assert pinned["is_pinned"] is True
    assert pinned["share"] == 70

    other = [o for o in data["offers"] if o["offer_id"] == 3002][0]
    assert other["share"] == 30


@pytest.mark.asyncio
async def test_unpin_weight(client):
    await client.get("/api/editor/campaigns/1001/streams")
    await client.put("/api/editor/streams/5002/offers/3001", json={"share": 70})

    resp = await client.delete("/api/editor/streams/5002/offers/3001/pin")
    assert resp.status_code == 200
    data = resp.json()

    unpinned = [o for o in data["offers"] if o["offer_id"] == 3001][0]
    assert unpinned["is_pinned"] is False

    active = [o for o in data["offers"] if o["state"] == "active"]
    assert sum(o["share"] for o in active) == 100


@pytest.mark.asyncio
async def test_publish(client):
    await client.get("/api/editor/campaigns/1001/streams")
    await client.post("/api/editor/streams/5002/offers", json={"offer_id": 3003})

    resp = await client.post("/api/editor/streams/5002/publish")
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_dirty"] is False


@pytest.mark.asyncio
async def test_cancel(client):
    await client.get("/api/editor/campaigns/1001/streams")
    await client.post("/api/editor/streams/5002/offers", json={"offer_id": 3003})

    resp = await client.post("/api/editor/streams/5002/cancel")
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_dirty"] is False

    active = [o for o in data["offers"] if o["state"] == "active"]
    assert len(active) == 2
    offer_ids = {o["offer_id"] for o in active}
    assert 3003 not in offer_ids


@pytest.mark.asyncio
async def test_cancel_restores_removed(client):
    await client.get("/api/editor/campaigns/1001/streams")
    await client.delete("/api/editor/streams/5002/offers/3001")

    resp = await client.post("/api/editor/streams/5002/cancel")
    assert resp.status_code == 200
    data = resp.json()

    all_active = [o for o in data["offers"] if o["state"] == "active"]
    assert len(all_active) == 2
