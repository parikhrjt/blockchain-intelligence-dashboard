"""Tests for external API clients (mocked HTTP)."""

from unittest.mock import MagicMock, patch

import httpx
import pytest

from app.clients.coingecko import CoinGeckoClient
from app.clients.defillama import DefiLlamaClient
from app.core.exceptions import APIClientError


class TestCoinGeckoClient:
    def test_get_prices_parses_response(self):
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "bitcoin": {
                "usd": 65000,
                "usd_24h_vol": 25000000000,
                "usd_market_cap": 1200000000000,
                "usd_24h_change": 5.2,
            },
            "ethereum": {
                "usd": 3500,
                "usd_24h_vol": 12000000000,
                "usd_market_cap": 420000000000,
                "usd_24h_change": -3.1,
            },
        }
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.Client") as mock_client_cls:
            mock_client = MagicMock()
            mock_client.__enter__ = MagicMock(return_value=mock_client)
            mock_client.__exit__ = MagicMock(return_value=False)
            mock_client.get.return_value = mock_response
            mock_client_cls.return_value = mock_client

            client = CoinGeckoClient(base_url="https://api.coingecko.com/api/v3")
            prices = client.get_prices(["bitcoin", "ethereum"])

        assert len(prices) == 2
        assert prices[0]["token_id"] == "bitcoin"
        assert prices[0]["price_usd"] == 65000

    def test_get_prices_raises_on_http_error(self):
        with patch("httpx.Client") as mock_client_cls:
            mock_client = MagicMock()
            mock_client.__enter__ = MagicMock(return_value=mock_client)
            mock_client.__exit__ = MagicMock(return_value=False)
            mock_client.get.side_effect = httpx.ConnectError("connection refused")
            mock_client_cls.return_value = mock_client

            client = CoinGeckoClient(base_url="https://api.coingecko.com/api/v3")
            with pytest.raises(APIClientError):
                client.get_prices(["bitcoin"])


class TestDefiLlamaClient:
    def test_filter_protocols(self):
        mock_response = MagicMock()
        mock_response.json.return_value = [
            {"slug": "aave-v3", "name": "Aave V3", "chain": "multi", "tvl": 10e9, "change_1d": 2.5},
            {"slug": "lido", "name": "Lido", "chain": "multi", "tvl": 25e9, "change_1d": 1.0},
            {"slug": "other", "name": "Other", "chain": "ethereum", "tvl": 1e6, "change_1d": 0},
        ]
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.Client") as mock_client_cls:
            mock_client = MagicMock()
            mock_client.__enter__ = MagicMock(return_value=mock_client)
            mock_client.__exit__ = MagicMock(return_value=False)
            mock_client.get.return_value = mock_response
            mock_client_cls.return_value = mock_client

            client = DefiLlamaClient(base_url="https://api.llama.fi")
            result = client.filter_protocols(["aave-v3", "lido"])

        assert len(result) == 2
        slugs = {r["protocol"] for r in result}
        assert "aave-v3" in slugs
        assert "lido" in slugs

    def test_get_protocol_tvl(self):
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "chain": "multi",
            "tvl": [
                {"date": 1, "totalLiquidityUSD": 9e9},
                {"date": 2, "totalLiquidityUSD": 10e9},
            ],
        }
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.Client") as mock_client_cls:
            mock_client = MagicMock()
            mock_client.__enter__ = MagicMock(return_value=mock_client)
            mock_client.__exit__ = MagicMock(return_value=False)
            mock_client.get.return_value = mock_response
            mock_client_cls.return_value = mock_client

            client = DefiLlamaClient(base_url="https://api.llama.fi")
            result = client.get_protocol_tvl("aave-v3")

        assert result["tvl_usd"] == 10e9
        assert result["change_1d_pct"] > 0
