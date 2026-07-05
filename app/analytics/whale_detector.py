"""Whale transaction detection with configurable thresholds."""

from app.core.config import get_settings


class WhaleDetector:
    """Flag transactions exceeding a USD value threshold."""

    def __init__(self, threshold_usd: float | None = None):
        settings = get_settings()
        self.threshold_usd = (
            threshold_usd if threshold_usd is not None else settings.whale_threshold_usd
        )

    def is_whale(self, amount_usd: float) -> bool:
        return amount_usd >= self.threshold_usd

    def classify(self, amount_usd: float) -> str:
        if amount_usd >= self.threshold_usd * 5:
            return "mega_whale"
        if amount_usd >= self.threshold_usd:
            return "whale"
        if amount_usd >= self.threshold_usd * 0.1:
            return "large"
        return "normal"
