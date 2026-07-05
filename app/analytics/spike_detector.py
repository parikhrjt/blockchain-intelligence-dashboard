"""Unusual volume and TVL spike detection."""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import TokenPrice, TvlSnapshot


class SpikeDetector:
    """Detect anomalous volume and TVL changes."""

    def __init__(self, db: Session):
        self.db = db
        self.settings = get_settings()

    def detect_volume_spikes(self) -> list[dict]:
        """Compare latest volume to rolling average and flag spikes."""
        cutoff = datetime.now(timezone.utc) - timedelta(hours=48)
        rows = (
            self.db.query(TokenPrice)
            .filter(TokenPrice.fetched_at >= cutoff)
            .order_by(TokenPrice.fetched_at)
            .all()
        )
        if not rows:
            return []

        by_token: dict[str, list[TokenPrice]] = {}
        for row in rows:
            by_token.setdefault(row.token_id, []).append(row)

        spikes = []
        for token_id, snapshots in by_token.items():
            if len(snapshots) < 2:
                continue
            latest = snapshots[-1]
            prev_volumes = [s.volume_24h for s in snapshots[:-1] if s.volume_24h > 0]
            if not prev_volumes:
                continue
            avg_volume = sum(prev_volumes) / len(prev_volumes)
            if avg_volume == 0:
                continue
            change_pct = (latest.volume_24h - avg_volume) / avg_volume * 100
            if change_pct >= self.settings.volume_spike_pct:
                vol_threshold = self.settings.volume_spike_pct * 2
                severity = "high" if change_pct >= vol_threshold else "medium"
                spikes.append({
                    "token_id": token_id,
                    "symbol": latest.symbol,
                    "volume_24h": latest.volume_24h,
                    "avg_volume": round(avg_volume, 2),
                    "change_pct": round(change_pct, 2),
                    "severity": severity,
                })
        return spikes

    def detect_tvl_spikes(self) -> list[dict]:
        """Flag protocols with significant TVL changes."""
        cutoff = datetime.now(timezone.utc) - timedelta(hours=48)
        rows = (
            self.db.query(TvlSnapshot)
            .filter(TvlSnapshot.fetched_at >= cutoff)
            .order_by(TvlSnapshot.fetched_at)
            .all()
        )
        if not rows:
            return []

        by_protocol: dict[str, list[TvlSnapshot]] = {}
        for row in rows:
            by_protocol.setdefault(row.protocol, []).append(row)

        spikes = []
        for protocol, snapshots in by_protocol.items():
            latest = snapshots[-1]
            if abs(latest.change_1d_pct) >= self.settings.tvl_spike_pct:
                tvl_threshold = self.settings.tvl_spike_pct * 2
                severity = "high" if abs(latest.change_1d_pct) >= tvl_threshold else "medium"
                spikes.append({
                    "protocol": protocol,
                    "tvl_usd": latest.tvl_usd,
                    "change_1d_pct": latest.change_1d_pct,
                    "severity": severity,
                })
        return spikes

    def risk_signals(self) -> list[dict]:
        """Aggregate risk signals from volume and TVL spikes."""
        signals = []
        for spike in self.detect_volume_spikes():
            msg = f"Unusual volume on {spike['symbol']}: +{spike['change_pct']:.1f}% vs avg"
            signals.append({
                "type": "volume_spike",
                "asset": spike["symbol"],
                "message": msg,
                "severity": spike["severity"],
                "data": spike,
            })
        for spike in self.detect_tvl_spikes():
            direction = "inflow" if spike["change_1d_pct"] > 0 else "outflow"
            msg = f"TVL {direction} on {spike['protocol']}: {spike['change_1d_pct']:+.1f}%"
            signals.append({
                "type": "tvl_spike",
                "asset": spike["protocol"],
                "message": msg,
                "severity": spike["severity"],
                "data": spike,
            })
        return signals
