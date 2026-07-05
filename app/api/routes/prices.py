"""Token price endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.analytics.price_tracker import PriceTracker
from app.api.schemas import PriceResponse, PricesListResponse
from app.db.session import get_db

router = APIRouter()


@router.get("/prices", response_model=PricesListResponse)
async def list_prices(
    db: Session = Depends(get_db),
    include_movers: bool = Query(default=True),
) -> PricesListResponse:
    tracker = PriceTracker(db)
    latest = tracker.get_latest_prices()
    prices = [PriceResponse(**p) for p in latest]
    movers = []
    if include_movers:
        movers = [PriceResponse(**p) for p in tracker.detect_movers()]
    return PricesListResponse(prices=prices, movers=movers)


@router.get("/prices/{token_id}", response_model=PriceResponse)
async def get_price(token_id: str, db: Session = Depends(get_db)) -> PriceResponse:
    tracker = PriceTracker(db)
    latest = tracker.get_latest_prices()
    match = next((p for p in latest if p["token_id"] == token_id), None)
    if not match:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Token {token_id} not found")
    return PriceResponse(**match)
