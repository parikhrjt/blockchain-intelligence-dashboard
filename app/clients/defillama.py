"""DefiLlama free API client."""

from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import get_settings
from app.core.exceptions import APIClientError
from app.core.logging import get_logger

logger = get_logger(__name__)


class DefiLlamaClient:
    """Fetch DeFi TVL data from DefiLlama (free, no API key)."""

    def __init__(self, base_url: str | None = None, timeout: int | None = None):
        settings = get_settings()
        self.base_url = (base_url or settings.defillama_base_url).rstrip("/")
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
            logger.error("defillama_request_failed", url=url, error=str(exc))
            raise APIClientError(f"DefiLlama request failed: {exc}") from exc

    def get_protocols(self) -> list[dict[str, Any]]:
        """List all protocols with current TVL."""
        data = self._get("/protocols")
        return [
            {
                "protocol": p.get("slug", p.get("name", "")).lower(),
                "name": p.get("name", ""),
                "chain": p.get("chain", "multi"),
                "tvl_usd": float(p.get("tvl", 0) or 0),
                "change_1d_pct": float(p.get("change_1d", 0) or 0),
            }
            for p in data
        ]

    def get_protocol_tvl(self, protocol_slug: str) -> dict[str, Any]:
        """Fetch TVL history for a single protocol."""
        data = self._get(f"/protocol/{protocol_slug}")
        tvl_history = data.get("tvl", [])
        current = float(tvl_history[-1]["totalLiquidityUSD"]) if tvl_history else 0.0
        prev = float(tvl_history[-2]["totalLiquidityUSD"]) if len(tvl_history) > 1 else current
        change_pct = ((current - prev) / prev * 100) if prev else 0.0
        return {
            "protocol": protocol_slug,
            "chain": data.get("chain", "multi"),
            "tvl_usd": current,
            "change_1d_pct": change_pct,
        }

    def filter_protocols(self, slugs: list[str]) -> list[dict[str, Any]]:
        """Return TVL data for tracked protocol slugs."""
        all_protocols = self.get_protocols()
        slug_set = {s.lower() for s in slugs}
        return [p for p in all_protocols if p["protocol"] in slug_set]
