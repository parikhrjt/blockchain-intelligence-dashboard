"""Tests for analytics modules."""

from datetime import datetime, timedelta, timezone

from app.analytics.price_tracker import PriceTracker
from app.analytics.spike_detector import SpikeDetector
from app.analytics.wallet_scorer import WalletScorer
from app.analytics.whale_detector import WhaleDetector
from app.db.models import TokenPrice, Transaction, TvlSnapshot


class TestWhaleDetector:
    def test_whale_above_threshold(self):
        detector = WhaleDetector(threshold_usd=100_000)
        assert detector.is_whale(150_000) is True
        assert detector.is_whale(50_000) is False

    def test_classify_tiers(self):
        detector = WhaleDetector(threshold_usd=100_000)
        assert detector.classify(600_000) == "mega_whale"
        assert detector.classify(200_000) == "whale"
        assert detector.classify(50_000) == "large"
        assert detector.classify(1_000) == "normal"


class TestWalletScorer:
    def test_compute_score_empty(self, db_session):
        scorer = WalletScorer(db_session)
        result = scorer.compute_score("0xnonexistent")
        assert result["activity_score"] == 0.0
        assert result["tx_count"] == 0

    def test_compute_score_with_transactions(self, db_session):
        now = datetime.now(timezone.utc)
        for i in range(5):
            db_session.add(Transaction(
                tx_hash=f"0xhash{i}",
                wallet_address="0xabc123",
                token_symbol="ETH",
                amount_usd=200_000.0,
                direction="in",
                is_whale=True,
                timestamp=now - timedelta(days=i),
            ))
        db_session.commit()

        scorer = WalletScorer(db_session)
        result = scorer.compute_score("0xabc123")
        assert result["tx_count"] == 5
        assert result["whale_tx_count"] == 5
        assert result["activity_score"] > 0


class TestPriceTracker:
    def test_detect_movers(self, db_session):
        now = datetime.now(timezone.utc)
        db_session.add(TokenPrice(
            token_id="bitcoin", symbol="BTC", price_usd=65000,
            volume_24h=1e9, market_cap=1e12, price_change_24h_pct=15.0,
            fetched_at=now,
        ))
        db_session.add(TokenPrice(
            token_id="ethereum", symbol="ETH", price_usd=3500,
            volume_24h=5e8, market_cap=4e11, price_change_24h_pct=2.0,
            fetched_at=now,
        ))
        db_session.commit()

        tracker = PriceTracker(db_session, spike_pct=10.0)
        movers = tracker.detect_movers()
        assert len(movers) == 1
        assert movers[0]["token_id"] == "bitcoin"


class TestSpikeDetector:
    def test_volume_spike_detection(self, db_session):
        now = datetime.now(timezone.utc)
        for i, vol in enumerate([1e9, 1e9, 1e9, 5e9]):
            db_session.add(TokenPrice(
                token_id="bitcoin", symbol="BTC", price_usd=65000,
                volume_24h=vol, market_cap=1e12, price_change_24h_pct=0,
                fetched_at=now - timedelta(hours=3 - i),
            ))
        db_session.commit()

        detector = SpikeDetector(db_session)
        spikes = detector.detect_volume_spikes()
        assert len(spikes) >= 1
        assert spikes[0]["token_id"] == "bitcoin"

    def test_tvl_spike_detection(self, db_session):
        now = datetime.now(timezone.utc)
        db_session.add(TvlSnapshot(
            protocol="lido", chain="multi", tvl_usd=25e9,
            change_1d_pct=20.0, fetched_at=now,
        ))
        db_session.commit()

        detector = SpikeDetector(db_session)
        spikes = detector.detect_tvl_spikes()
        assert len(spikes) == 1
        assert spikes[0]["protocol"] == "lido"

    def test_risk_signals(self, db_session):
        now = datetime.now(timezone.utc)
        db_session.add(TvlSnapshot(
            protocol="aave-v3", chain="multi", tvl_usd=10e9,
            change_1d_pct=20.0, fetched_at=now,
        ))
        db_session.commit()

        signals = SpikeDetector(db_session).risk_signals()
        assert any(s["type"] == "tvl_spike" for s in signals)
