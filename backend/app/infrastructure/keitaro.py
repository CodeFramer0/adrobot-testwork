from typing import Any

import httpx

from app.config import settings


class KeitaroClient:
    def __init__(self) -> None:
        self._base = settings.keitaro_base_url.rstrip("/")
        self._headers = {"Api-Key": settings.keitaro_api_key, "Accept": "application/json"}

    async def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.request(
                method, f"{self._base}{path}", headers=self._headers, **kwargs
            )
            resp.raise_for_status()
            return resp.json()

    async def list_campaigns(self) -> list[dict]:
        return await self._request("GET", "/campaigns")

    async def get_campaign(self, campaign_id: int) -> dict:
        return await self._request("GET", f"/campaigns/{campaign_id}")

    async def create_campaign(self, data: dict) -> dict:
        return await self._request("POST", "/campaigns", json=data)

    async def get_streams(self, campaign_id: int) -> list[dict]:
        return await self._request("GET", f"/campaigns/{campaign_id}/streams")

    async def create_stream(self, data: dict) -> dict:
        return await self._request("POST", "/streams", json=data)

    async def update_stream(self, stream_id: int, data: dict) -> dict:
        return await self._request("PUT", f"/streams/{stream_id}", json=data)

    async def list_offers(self) -> list[dict]:
        return await self._request("GET", "/offers")

    async def get_offer(self, offer_id: int) -> dict:
        return await self._request("GET", f"/offers/{offer_id}")


keitaro = KeitaroClient()
