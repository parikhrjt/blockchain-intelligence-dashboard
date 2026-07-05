"""Token price movement tracking and trend analysis."""

from datetime import datetime, timedelta, timezone

import pandas as pd
from sqlalchemy.orm import Session

from app.db.models import TokenPrice


class PriceTracker:
    """Track price movements and identify significant changes."""

    def __init__(self, db: Session, spike_pct: float | None = None):
        from app.core.config import get_settings

        self.db = db
        settings = get_settings()
        self.spike_pct = spike_pct or settings.price_spike_pct

    def get_latest_prices(self) -> list[dict]:
        """Return the most recent price snapshot per token."""
        from sqlalchemy import func

        subq = (
            self.db.query(
                TokenPrice.token_id,
                func.max(TokenPrice.fetched_at).label("max_at"),
            )
            .group_by(TokenPrice.token_id)
            .subquery()
        )

        rows = (
            self.db.query(TokenPrice)
            .join(
                subq,
                (TokenPrice.token_id == subq.c.token_id) & (TokenPrice.fetched_at == subq.c.max_at),
            )
            .all()
        )
        return [self._to_dict(r) for r in rows]

    def _to_dict(self, record: TokenPrice) -> dict:
        return {
            "token_id": record.token_id,
            "symbol": record.symbol,
            "price_usd": record.price_usd,
            "volume_24h": record.volume_24h,
            "market_cap": record.market_cap,
            "price_change_24h_pct": record.price_change_24h_pct,
            "fetched_at": record.fetched_at.isoformat() if record.fetched_at else None,
        }

    def get_price_history(self, token_id: str, hours: int = 48) -> pd.DataFrame:
        """Return price history as a DataFrame for charting."""
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
        rows = (
            self.db.query(TokenPrice)
            .filter(TokenPrice.token_id == token_id, TokenPrice.fetched_at >= cutoff)
            .order_by(TokenPrice.fetched_at)
            .all()
        )
        if not rows:
            return pd.DataFrame(columns=["fetched_at", "price_usd", "volume_24h"])
        return pd.DataFrame([
            {
                "fetched_at": r.fetched_at,
                "price_usd": r.price_usd,
                "volume_24h": r.volume_24h,
                "price_change_24h_pct": r.price_change_24h_pct,
            }
            for r in rows
        ])

    def detect_movers(self) -> list[dict]:
        """Identify tokens with significant 24h price movement."""
        latest = self.get_latest_prices()
        movers = [
            p for p in latest
            if abs(p["price_change_24h_pct"]) >= self.spike_pct
        ]
        return sorted(movers, key=lambda x: abs(x["price_change_24h_pct"]), reverse=True)

    def compute_trend(self, token_id: str) -> str:
        """Simple trend label based on recent snapshots."""
        df = self.get_price_history(token_id, hours=24)
        if len(df) < 2:
            return "insufficient_data"
        first = df["price_usd"].iloc[0]
        last = df["price_usd"].iloc[-1]
        change = (last - first) / first * 100 if first else 0
        if change > 2:
            return "bullish"
        if change < -2:
            return "bearish"
        return "neutral"
