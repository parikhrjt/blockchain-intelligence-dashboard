"""CoinGecko free API client."""

from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import get_settings
from app.core.exceptions import APIClientError
from app.core.logging import get_logger

logger = get_logger(__name__)


class CoinGeckoClient:
    """Fetch crypto prices and market data from CoinGecko (free tier)."""

    def __init__(self, base_url: str | None = None, timeout: int | None = None):
        settings = get_settings()
        self.base_url = (base_url or settings.coingecko_base_url).rstrip("/")
        self.timeout = timeout or settings.api_request_timeout

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        reraise=True,
    )
    def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        url = f"{self.base_url}{path}"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.get(url, params=params)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPError as exc:
            logger.error("coingecko_request_failed", url=url, error=str(exc))
            raise APIClientError(f"CoinGecko request failed: {exc}") from exc

    def get_prices(self, token_ids: list[str], vs_currency: str = "usd") -> list[dict[str, Any]]:
        """Fetch current prices for a list of CoinGecko token IDs."""
        if not token_ids:
            return []

        ids_param = ",".join(token_ids)
        data = self._get(
            "/simple/price",
            params={
                "ids": ids_param,
                "vs_currencies": vs_currency,
                "include_24hr_vol": "true",
                "include_market_cap": "true",
                "include_24hr_change": "true",
            },
        )

        results = []
        for token_id in token_ids:
            entry = data.get(token_id, {})
            if not entry:
                continue
            results.append({
                "token_id": token_id,
                "symbol": token_id[:3].upper(),
                "price_usd": float(entry.get(vs_currency, 0)),
                "volume_24h": float(entry.get(f"{vs_currency}_24h_vol", 0)),
                "market_cap": float(entry.get(f"{vs_currency}_market_cap", 0)),
                "price_change_24h_pct": float(entry.get(f"{vs_currency}_24h_change", 0)),
            })
        return results

    def get_market_chart(self, token_id: str, days: int = 7) -> list[dict[str, Any]]:
        """Fetch historical price points for trend analysis."""
        data = self._get(
            f"/coins/{token_id}/market_chart",
            params={"vs_currency": "usd", "days": days},
        )
        prices = data.get("prices", [])
        return [{"timestamp_ms": p[0], "price_usd": p[1]} for p in prices]
