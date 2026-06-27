from fastapi import APIRouter, HTTPException

from app.domain.schemas import CampaignCreateRequest, CampaignCreateResponse
from app.domain.services import CampaignService

router = APIRouter(prefix="/api/campaigns", tags=["campaigns"])


@router.post("", response_model=CampaignCreateResponse, status_code=201)
async def create_campaign(req: CampaignCreateRequest):
    try:
        service = CampaignService()
        return await service.create(req)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
