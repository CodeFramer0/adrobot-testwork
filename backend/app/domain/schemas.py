from pydantic import BaseModel


class CampaignCreateRequest(BaseModel):
    name: str
    geo: list[str]
    offer_id: int


class CampaignCreateResponse(BaseModel):
    campaign_id: int
    campaign_name: str
    campaign_url: str
    flow1_id: int
    flow2_id: int


class OfferResponse(BaseModel):
    offer_id: int
    offer_name: str
    share: int
    is_pinned: bool
    state: str
    source: str


class StreamResponse(BaseModel):
    stream_id: int
    stream_name: str
    position: int
    has_offers: bool
    is_dirty: bool
    filter_info: str
    clicks_today: int
    offers: list[OfferResponse]


class CampaignStreamsResponse(BaseModel):
    campaign_id: int
    campaign_name: str
    keitaro_url: str
    streams: list[StreamResponse]


class AddOfferRequest(BaseModel):
    offer_id: int


class PinWeightRequest(BaseModel):
    share: int


class OfferSearchResult(BaseModel):
    id: int
    name: str
    group: str
    preview_path: str = ""


class KeitaroCampaignShort(BaseModel):
    id: int
    name: str
    group: str | None = ""
    domain: str | None = ""
