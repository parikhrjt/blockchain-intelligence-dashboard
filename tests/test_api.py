"""Tests for FastAPI endpoints."""

from fastapi.testclient import TestClient

from tests.conftest import MockCoinGeckoClient, MockDefiLlamaClient


class TestHealthEndpoint:
    def test_health_returns_200(self, client: TestClient):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "version" in data
        assert "components" in data
        assert data["components"]["database"] is True


class TestPricesEndpoint:
    def test_prices_empty(self, client: TestClient):
        response = client.get("/prices")
        assert response.status_code == 200
        data = response.json()
        assert "prices" in data
        assert isinstance(data["prices"], list)

    def test_prices_after_sync(self, client: TestClient, monkeypatch, mock_coingecko_prices, mock_defillama_protocols):
        monkeypatch.setattr(
            "app.ingestion.pipeline.CoinGeckoClient",
            lambda: MockCoinGeckoClient(mock_coingecko_prices),
        )
        monkeypatch.setattr(
            "app.ingestion.pipeline.DefiLlamaClient",
            lambda: MockDefiLlamaClient(mock_defillama_protocols),
        )
        sync = client.post("/sync", json={"mock_tx_count": 10})
        assert sync.status_code == 200

        response = client.get("/prices")
        assert response.status_code == 200
        data = response.json()
        assert len(data["prices"]) >= 1


class TestTvlEndpoint:
    def test_tvl_after_sync(self, client: TestClient, monkeypatch, mock_coingecko_prices, mock_defillama_protocols):
        monkeypatch.setattr(
            "app.ingestion.pipeline.CoinGeckoClient",
            lambda: MockCoinGeckoClient(mock_coingecko_prices),
        )
        monkeypatch.setattr(
            "app.ingestion.pipeline.DefiLlamaClient",
            lambda: MockDefiLlamaClient(mock_defillama_protocols),
        )
        client.post("/sync", json={"mock_tx_count": 5})

        response = client.get("/tvl")
        assert response.status_code == 200
        data = response.json()
        assert len(data["snapshots"]) >= 1


class TestWalletsEndpoint:
    def test_wallets_after_sync(self, client: TestClient, monkeypatch, mock_coingecko_prices, mock_defillama_protocols):
        monkeypatch.setattr(
            "app.ingestion.pipeline.CoinGeckoClient",
            lambda: MockCoinGeckoClient(mock_coingecko_prices),
        )
        monkeypatch.setattr(
            "app.ingestion.pipeline.DefiLlamaClient",
            lambda: MockDefiLlamaClient(mock_defillama_protocols),
        )
        client.post("/sync", json={"mock_tx_count": 30})

        response = client.get("/wallets")
        assert response.status_code == 200
        data = response.json()
        assert "wallets" in data
        assert "whale_transactions" in data


class TestAlertsEndpoint:
    def test_alerts_after_sync(self, client: TestClient, monkeypatch, mock_coingecko_prices, mock_defillama_protocols):
        monkeypatch.setattr(
            "app.ingestion.pipeline.CoinGeckoClient",
            lambda: MockCoinGeckoClient(mock_coingecko_prices),
        )
        monkeypatch.setattr(
            "app.ingestion.pipeline.DefiLlamaClient",
            lambda: MockDefiLlamaClient(mock_defillama_protocols),
        )
        client.post("/sync", json={"mock_tx_count": 30})

        response = client.get("/alerts")
        assert response.status_code == 200
        data = response.json()
        assert "alerts" in data
        assert "risk_signals" in data


class TestSyncEndpoint:
    def test_sync_with_mocks(self, client: TestClient, monkeypatch, mock_coingecko_prices, mock_defillama_protocols):
        monkeypatch.setattr(
            "app.ingestion.pipeline.CoinGeckoClient",
            lambda: MockCoinGeckoClient(mock_coingecko_prices),
        )
        monkeypatch.setattr(
            "app.ingestion.pipeline.DefiLlamaClient",
            lambda: MockDefiLlamaClient(mock_defillama_protocols),
        )
        response = client.post("/sync", json={"mock_tx_count": 15})
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["prices"] >= 1
        assert data["tvl"] >= 1
        assert data["transactions"] == 15
