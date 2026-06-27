from fastapi import APIRouter

from app.domain.schemas import OfferSearchResult
from app.infrastructure.keitaro import keitaro

router = APIRouter(prefix="/api/offers", tags=["offers"])


@router.get("/search", response_model=list[OfferSearchResult])
async def search_offers(q: str = ""):
    all_offers = await keitaro.list_offers()
    query = q.lower().strip()

    results = []
    for o in all_offers:
        if o.get("state") != "active":
            continue
        name = o.get("name", "")
        if query and query not in name.lower() and query not in str(o.get("id", "")):
            continue
        results.append(
            OfferSearchResult(
                id=o["id"],
                name=name,
                group=o.get("group", ""),
                preview_path=o.get("preview_path", ""),
            )
        )

    return results[:50]
