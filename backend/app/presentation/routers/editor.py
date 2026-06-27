from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.domain.schemas import (
    AddOfferRequest,
    CampaignStreamsResponse,
    KeitaroCampaignShort,
    PinWeightRequest,
    StreamResponse,
)
from app.domain.services import EditorService
from app.infrastructure.keitaro import keitaro

router = APIRouter(prefix="/api/editor", tags=["editor"])


def _editor(db: AsyncSession = Depends(get_db)) -> EditorService:
    return EditorService(db)


@router.get("/campaigns", response_model=list[KeitaroCampaignShort])
async def list_campaigns():
    campaigns = await keitaro.list_campaigns()
    return [
        KeitaroCampaignShort(
            id=c["id"],
            name=c["name"],
            group=c.get("group", ""),
            domain=c.get("domain", ""),
        )
        for c in campaigns
        if c.get("state") == "active"
    ]


@router.get("/campaigns/{campaign_id}/streams", response_model=CampaignStreamsResponse)
async def get_streams(campaign_id: int, editor: EditorService = Depends(_editor)):
    try:
        return await editor.sync_streams(campaign_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/streams/{stream_id}/offers", response_model=StreamResponse)
async def add_offer(
    stream_id: int, req: AddOfferRequest, editor: EditorService = Depends(_editor)
):
    try:
        return await editor.add_offer(stream_id, req)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/streams/{stream_id}/offers/{offer_id}", response_model=StreamResponse)
async def remove_offer(
    stream_id: int, offer_id: int, editor: EditorService = Depends(_editor)
):
    try:
        return await editor.remove_offer(stream_id, offer_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post(
    "/streams/{stream_id}/offers/{offer_id}/restore", response_model=StreamResponse
)
async def restore_offer(
    stream_id: int, offer_id: int, editor: EditorService = Depends(_editor)
):
    try:
        return await editor.restore_offer(stream_id, offer_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put("/streams/{stream_id}/offers/{offer_id}", response_model=StreamResponse)
async def pin_weight(
    stream_id: int,
    offer_id: int,
    req: PinWeightRequest,
    editor: EditorService = Depends(_editor),
):
    try:
        return await editor.pin_weight(stream_id, offer_id, req.share)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/streams/{stream_id}/offers/{offer_id}/pin", response_model=StreamResponse)
async def unpin_weight(
    stream_id: int, offer_id: int, editor: EditorService = Depends(_editor)
):
    try:
        return await editor.unpin_weight(stream_id, offer_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/streams/{stream_id}/publish", response_model=StreamResponse)
async def publish(stream_id: int, editor: EditorService = Depends(_editor)):
    try:
        return await editor.publish(stream_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/streams/{stream_id}/cancel", response_model=StreamResponse)
async def cancel(stream_id: int, editor: EditorService = Depends(_editor)):
    try:
        return await editor.cancel(stream_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
