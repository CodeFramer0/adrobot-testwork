import re
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import set_committed_value

from app.config import settings
from app.domain.models import LocalOffer, LocalStream
from app.domain.schemas import (
    AddOfferRequest,
    CampaignCreateRequest,
    CampaignCreateResponse,
    CampaignStreamsResponse,
    OfferResponse,
    StreamResponse,
)
from app.infrastructure.keitaro import keitaro


class CampaignService:
    async def create(self, req: CampaignCreateRequest) -> CampaignCreateResponse:
        if not req.geo:
            raise ValueError("At least one geo code is required")

        slug = re.sub(r"[^a-z0-9]+", "-", req.name.lower()).strip("-")
        alias = f"{slug}-{uuid.uuid4().hex[:8]}"

        campaign = await keitaro.create_campaign(
            {
                "alias": alias,
                "name": req.name,
                "domain_id": settings.keitaro_domain_id,
                "group_id": settings.keitaro_group_id,
                "traffic_source_id": settings.keitaro_traffic_source_id,
                "cost_type": "CPC",
                "cost_auto": True,
            }
        )
        cid = campaign["id"]

        geo_label = ",".join(req.geo)
        flow1 = await keitaro.create_stream(
            {
                "campaign_id": cid,
                "type": "regular",
                "name": f"{geo_label} → Google",
                "schema": "redirect",
                "action_type": "http",
                "action_payload": "https://www.google.com/",
                "collect_clicks": True,
                "filters": [{"name": "country", "mode": "accept", "payload": req.geo}],
            }
        )

        flow2 = await keitaro.create_stream(
            {
                "campaign_id": cid,
                "type": "regular",
                "name": "Offer fallback",
                "schema": "landings",
                "action_type": "http",
                "collect_clicks": True,
                "offers": [{"offer_id": req.offer_id, "share": 100, "state": "active"}],
            }
        )

        domain = campaign.get("domain", "")
        alias = campaign.get("alias", "")
        url = f"{domain}{alias}" if domain else alias

        return CampaignCreateResponse(
            campaign_id=cid,
            campaign_name=campaign["name"],
            campaign_url=url,
            flow1_id=flow1["id"],
            flow2_id=flow2["id"],
        )


class EditorService:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def sync_streams(self, campaign_id: int) -> CampaignStreamsResponse:
        kt_streams = await keitaro.get_streams(campaign_id)
        kt_campaign = await keitaro.get_campaign(campaign_id)

        result_streams: list[StreamResponse] = []

        for kt_s in kt_streams:
            stream_id = kt_s["id"]
            kt_offers = kt_s.get("offers") or []

            filter_parts = []
            for f in kt_s.get("filters") or []:
                payload = f.get("payload", [])
                filter_parts.append(f"{f['name']}: {','.join(payload) if isinstance(payload, list) else payload}")
            filter_info = "; ".join(filter_parts) if filter_parts else "None"

            if not kt_offers:
                result_streams.append(
                    StreamResponse(
                        stream_id=stream_id,
                        stream_name=kt_s.get("name", ""),
                        position=kt_s.get("position", 0),
                        has_offers=False,
                        is_dirty=False,
                        filter_info=filter_info,
                        clicks_today=0,
                        offers=[],
                    )
                )
                continue

            local_stream = await self._get_or_create_stream(
                campaign_id, stream_id, kt_s.get("name", "")
            )

            kt_offer_ids = {o["offer_id"] for o in kt_offers}
            local_offer_map = {o.offer_id: o for o in local_stream.offers}

            for kt_o in kt_offers:
                oid = kt_o["offer_id"]
                if oid not in local_offer_map:
                    offer_name = await self._resolve_offer_name(oid)
                    local_stream.offers.append(
                        LocalOffer(
                            offer_id=oid,
                            offer_name=offer_name,
                            share=kt_o.get("share", 0),
                            state="active",
                            source="keitaro",
                        )
                    )
                else:
                    lo = local_offer_map[oid]
                    if lo.source == "keitaro" and not local_stream.is_dirty:
                        lo.share = kt_o.get("share", 0)

            for lo in local_stream.offers:
                if lo.source == "keitaro" and lo.offer_id not in kt_offer_ids and lo.state == "active":
                    lo.state = "removed"
                    lo.share = 0
                    local_stream.is_dirty = True

            await self._db.commit()
            local_stream = await self._reload_stream(local_stream.stream_id)

            result_streams.append(self._build_stream_response(local_stream, kt_s))

        base = settings.keitaro_base_url.replace("/admin_api/v1", "")
        kt_url = f"{base}/admin/#!/campaigns/{campaign_id}"

        return CampaignStreamsResponse(
            campaign_id=campaign_id,
            campaign_name=kt_campaign.get("name", ""),
            keitaro_url=kt_url,
            streams=result_streams,
        )

    async def add_offer(self, stream_id: int, req: AddOfferRequest) -> StreamResponse:
        local_stream = await self._get_stream_by_id(stream_id)
        offer_name = await self._resolve_offer_name(req.offer_id)

        existing = next((o for o in local_stream.offers if o.offer_id == req.offer_id), None)
        if existing:
            if existing.state == "removed":
                existing.state = "active"
                existing.source = "local"
            else:
                return self._build_stream_response(local_stream)
        else:
            local_stream.offers.append(
                LocalOffer(
                    offer_id=req.offer_id,
                    offer_name=offer_name,
                    share=0,
                    state="active",
                    source="local",
                )
            )

        local_stream.is_dirty = True
        self._recalculate_weights(local_stream)
        await self._db.commit()
        local_stream = await self._reload_stream(local_stream.stream_id)
        return self._build_stream_response(local_stream)

    async def remove_offer(self, stream_id: int, offer_id: int) -> StreamResponse:
        local_stream = await self._get_stream_by_id(stream_id)
        offer = next((o for o in local_stream.offers if o.offer_id == offer_id), None)
        if not offer:
            raise ValueError(f"Offer {offer_id} not found in stream {stream_id}")

        offer.state = "removed"
        offer.share = 0
        offer.is_pinned = False
        local_stream.is_dirty = True
        self._recalculate_weights(local_stream)
        await self._db.commit()
        local_stream = await self._reload_stream(local_stream.stream_id)
        return self._build_stream_response(local_stream)

    async def restore_offer(self, stream_id: int, offer_id: int) -> StreamResponse:
        local_stream = await self._get_stream_by_id(stream_id)
        offer = next((o for o in local_stream.offers if o.offer_id == offer_id), None)
        if not offer:
            raise ValueError(f"Offer {offer_id} not found in stream {stream_id}")

        offer.state = "active"
        local_stream.is_dirty = True
        self._recalculate_weights(local_stream)
        await self._db.commit()
        local_stream = await self._reload_stream(local_stream.stream_id)
        return self._build_stream_response(local_stream)

    async def pin_weight(self, stream_id: int, offer_id: int, share: int) -> StreamResponse:
        local_stream = await self._get_stream_by_id(stream_id)
        offer = next((o for o in local_stream.offers if o.offer_id == offer_id), None)
        if not offer:
            raise ValueError(f"Offer {offer_id} not found in stream {stream_id}")

        offer.is_pinned = True
        offer.share = share
        local_stream.is_dirty = True
        self._recalculate_weights(local_stream)
        await self._db.commit()
        local_stream = await self._reload_stream(local_stream.stream_id)
        return self._build_stream_response(local_stream)

    async def unpin_weight(self, stream_id: int, offer_id: int) -> StreamResponse:
        local_stream = await self._get_stream_by_id(stream_id)
        offer = next((o for o in local_stream.offers if o.offer_id == offer_id), None)
        if not offer:
            raise ValueError(f"Offer {offer_id} not found in stream {stream_id}")

        offer.is_pinned = False
        local_stream.is_dirty = True
        self._recalculate_weights(local_stream)
        await self._db.commit()
        local_stream = await self._reload_stream(local_stream.stream_id)
        return self._build_stream_response(local_stream)

    async def publish(self, stream_id: int) -> StreamResponse:
        local_stream = await self._get_stream_by_id(stream_id)

        active_offers = [o for o in local_stream.offers if o.state == "active"]
        kt_offers = [
            {"offer_id": o.offer_id, "share": o.share, "state": "active"}
            for o in active_offers
        ]

        await keitaro.update_stream(stream_id, {"offers": kt_offers})

        to_remove = [o for o in local_stream.offers if o.state == "removed"]
        for o in to_remove:
            pass

        local_stream.is_dirty = False
        for o in local_stream.offers:
            if o.state == "active":
                o.source = "keitaro"

        await self._db.commit()
        local_stream = await self._reload_stream(local_stream.stream_id)
        return self._build_stream_response(local_stream)

    async def cancel(self, stream_id: int) -> StreamResponse:
        local_stream = await self._get_stream_by_id(stream_id)

        to_delete = [o for o in local_stream.offers if o.source == "local" and o.state == "active"]
        for o in to_delete:
            await self._db.delete(o)

        for o in local_stream.offers:
            if o.state == "removed":
                o.state = "active"
            o.is_pinned = False

        local_stream.is_dirty = False
        self._recalculate_weights(local_stream)
        await self._db.commit()
        local_stream = await self._reload_stream(local_stream.stream_id)
        return self._build_stream_response(local_stream)

    def _recalculate_weights(self, stream: LocalStream) -> None:
        active = [o for o in stream.offers if o.state == "active"]
        if not active:
            return

        pinned_total = sum(o.share for o in active if o.is_pinned)
        unpinned = [o for o in active if not o.is_pinned]

        remaining = max(0, 100 - pinned_total)
        if unpinned:
            each = remaining // len(unpinned)
            leftover = remaining - each * len(unpinned)
            for i, o in enumerate(unpinned):
                o.share = each + (1 if i < leftover else 0)

        for o in stream.offers:
            if o.state == "removed":
                o.share = 0

    async def _get_or_create_stream(
        self, campaign_id: int, stream_id: int, name: str
    ) -> LocalStream:
        stream = await self._load_stream(stream_id)
        if not stream:
            stream = LocalStream(
                campaign_id=campaign_id, stream_id=stream_id, stream_name=name
            )
            stream.offers = []
            self._db.add(stream)
            await self._db.flush()
        return stream

    async def _reload_stream(self, stream_id: int) -> LocalStream:
        await self._db.flush()
        return await self._load_stream(stream_id)

    async def _get_stream_by_id(self, stream_id: int) -> LocalStream:
        stream = await self._load_stream(stream_id)
        if not stream:
            raise ValueError(f"Stream {stream_id} not found locally")
        return stream

    async def _load_stream(self, stream_id: int) -> LocalStream | None:
        stmt = select(LocalStream).where(LocalStream.stream_id == stream_id)
        result = await self._db.execute(stmt)
        stream = result.scalar_one_or_none()
        if stream is None:
            return None
        offers_stmt = select(LocalOffer).where(LocalOffer.local_stream_id == stream.id)
        offers_result = await self._db.execute(offers_stmt)
        set_committed_value(stream, "offers", list(offers_result.scalars().all()))
        return stream

    async def _resolve_offer_name(self, offer_id: int) -> str:
        try:
            offer = await keitaro.get_offer(offer_id)
            return offer.get("name", f"Offer #{offer_id}")
        except Exception:
            return f"Offer #{offer_id}"

    def _build_stream_response(
        self, local_stream: LocalStream, kt_stream: dict | None = None
    ) -> StreamResponse:
        filter_info = "None"
        clicks_today = 0
        position = 0

        if kt_stream:
            filters = kt_stream.get("filters") or []
            parts = []
            for f in filters:
                payload = f.get("payload", [])
                parts.append(f"{f['name']}: {','.join(payload) if isinstance(payload, list) else payload}")
            filter_info = "; ".join(parts) if parts else "None"
            position = kt_stream.get("position", 0)

        return StreamResponse(
            stream_id=local_stream.stream_id,
            stream_name=local_stream.stream_name,
            position=position,
            has_offers=True,
            is_dirty=local_stream.is_dirty,
            filter_info=filter_info,
            clicks_today=clicks_today,
            offers=[
                OfferResponse(
                    offer_id=o.offer_id,
                    offer_name=o.offer_name,
                    share=o.share,
                    is_pinned=o.is_pinned,
                    state=o.state,
                    source=o.source,
                )
                for o in sorted(local_stream.offers, key=lambda x: (x.state != "active", x.id))
            ],
        )
