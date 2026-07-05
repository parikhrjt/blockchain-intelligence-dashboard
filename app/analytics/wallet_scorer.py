"""Wallet activity scoring based on transaction patterns."""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import Transaction


class WalletScorer:
    """Compute a 0–100 activity score for wallet addresses."""

    def __init__(self, db: Session, window_days: int | None = None):
        self.db = db
        settings = get_settings()
        self.window_days = window_days or settings.wallet_score_window_days

    def compute_score(self, address: str) -> dict:
        cutoff = datetime.now(timezone.utc) - timedelta(days=self.window_days)
        txs = (
            self.db.query(Transaction)
            .filter(Transaction.wallet_address == address, Transaction.timestamp >= cutoff)
            .all()
        )

        if not txs:
            return {
                "address": address,
                "activity_score": 0.0,
                "total_volume_usd": 0.0,
                "tx_count": 0,
                "whale_tx_count": 0,
                "last_active": None,
            }

        tx_count = len(txs)
        total_volume = sum(tx.amount_usd for tx in txs)
        whale_count = sum(1 for tx in txs if tx.is_whale)
        last_active = max(tx.timestamp for tx in txs)

        # Score components: frequency (40%), volume (35%), whale activity (25%)
        freq_score = min(tx_count / 20.0, 1.0) * 40
        vol_score = min(total_volume / 1_000_000.0, 1.0) * 35
        whale_score = min(whale_count / 5.0, 1.0) * 25
        activity_score = round(freq_score + vol_score + whale_score, 2)

        return {
            "address": address,
            "activity_score": activity_score,
            "total_volume_usd": round(total_volume, 2),
            "tx_count": tx_count,
            "whale_tx_count": whale_count,
            "last_active": last_active,
        }

    def top_wallets(self, limit: int = 10) -> list[dict]:
        from app.db.models import Wallet

        wallets = (
            self.db.query(Wallet)
            .order_by(Wallet.activity_score.desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "address": w.address,
                "label": w.label,
                "activity_score": w.activity_score,
                "total_volume_usd": w.total_volume_usd,
                "tx_count": w.tx_count,
                "last_active": w.last_active.isoformat() if w.last_active else None,
            }
            for w in wallets
        ]
