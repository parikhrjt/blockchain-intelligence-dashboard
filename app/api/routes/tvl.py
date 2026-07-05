"""TVL and DeFi protocol endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.analytics.spike_detector import SpikeDetector
from app.api.schemas import TvlListResponse, TvlResponse
from app.db.models import TvlSnapshot
from app.db.session import get_db

router = APIRouter()


@router.get("/tvl", response_model=TvlListResponse)
async def list_tvl(db: Session = Depends(get_db)) -> TvlListResponse:
    subq = (
        db.query(
            TvlSnapshot.protocol,
            func.max(TvlSnapshot.fetched_at).label("max_at"),
        )
        .group_by(TvlSnapshot.protocol)
        .subquery()
    )
    rows = (
        db.query(TvlSnapshot)
        .join(
            subq,
            (TvlSnapshot.protocol == subq.c.protocol) & (TvlSnapshot.fetched_at == subq.c.max_at),
        )
        .order_by(TvlSnapshot.tvl_usd.desc())
        .all()
    )
    snapshots = [
        TvlResponse(
            protocol=r.protocol,
            chain=r.chain,
            tvl_usd=r.tvl_usd,
            change_1d_pct=r.change_1d_pct,
            fetched_at=r.fetched_at.isoformat() if r.fetched_at else None,
        )
        for r in rows
    ]
    spikes = SpikeDetector(db).detect_tvl_spikes()
    return TvlListResponse(snapshots=snapshots, spikes=spikes)
