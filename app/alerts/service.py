"""Alert creation and multi-channel dispatch."""

import json

from sqlalchemy.orm import Session

from app.alerts.console import dispatch_console
from app.alerts.email import dispatch_email
from app.alerts.slack import dispatch_slack
from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.models import AlertRecord, TokenPrice, Transaction, TvlSnapshot

logger = get_logger(__name__)


class AlertService:
    """Create, persist, and dispatch blockchain intelligence alerts."""

    def __init__(self, db: Session):
        self.db = db
        self.settings = get_settings()

    def create_alert(
        self,
        alert_type: str,
        severity: str,
        message: str,
        payload: dict | None = None,
        dispatch: bool = True,
    ) -> AlertRecord:
        record = AlertRecord(
            alert_type=alert_type,
            severity=severity,
            message=message,
            payload_json=json.dumps(payload) if payload else None,
            dispatched=False,
        )
        self.db.add(record)
        self.db.flush()

        if dispatch:
            self._dispatch(record)
            record.dispatched = True

        self.db.commit()
        return record

    def _dispatch(self, record: AlertRecord) -> None:
        channels = []
        if self.settings.alerts_console_enabled:
            channels.append(dispatch_console(record.alert_type, record.severity, record.message))
        if self.settings.alerts_slack_enabled:
            channels.append(dispatch_slack(record.alert_type, record.severity, record.message))
        if self.settings.alerts_email_enabled:
            channels.append(dispatch_email(record.alert_type, record.severity, record.message))
        logger.info("alert_channels", alert_type=record.alert_type, channels_ok=sum(channels))

    def create_whale_alert(self, tx: Transaction, label: str | None = None) -> AlertRecord:
        wallet_display = label or tx.wallet_address[:10] + "..."
        message = (
            f"Whale {tx.direction}: ${tx.amount_usd:,.0f} {tx.token_symbol} "
            f"from {wallet_display}"
        )
        return self.create_alert(
            alert_type="whale_transaction",
            severity="high",
            message=message,
            payload={
                "tx_hash": tx.tx_hash,
                "wallet": tx.wallet_address,
                "amount_usd": tx.amount_usd,
                "token": tx.token_symbol,
                "direction": tx.direction,
            },
        )

    def create_price_spike_alert(self, price: TokenPrice) -> AlertRecord:
        direction = "surge" if price.price_change_24h_pct > 0 else "drop"
        message = (
            f"Price {direction}: {price.symbol} {price.price_change_24h_pct:+.1f}% "
            f"(${price.price_usd:,.2f})"
        )
        change_threshold = self.settings.price_spike_pct * 2
        severity = "high" if abs(price.price_change_24h_pct) >= change_threshold else "medium"
        return self.create_alert(
            alert_type="price_spike",
            severity=severity,
            message=message,
            payload={
                "token_id": price.token_id,
                "symbol": price.symbol,
                "price_usd": price.price_usd,
                "change_pct": price.price_change_24h_pct,
            },
        )

    def create_tvl_spike_alert(self, tvl: TvlSnapshot) -> AlertRecord:
        direction = "inflow" if tvl.change_1d_pct > 0 else "outflow"
        message = f"TVL {direction}: {tvl.protocol} {tvl.change_1d_pct:+.1f}% (${tvl.tvl_usd:,.0f})"
        severity = "high" if abs(tvl.change_1d_pct) >= self.settings.tvl_spike_pct * 2 else "medium"
        return self.create_alert(
            alert_type="tvl_spike",
            severity=severity,
            message=message,
            payload={
                "protocol": tvl.protocol,
                "tvl_usd": tvl.tvl_usd,
                "change_pct": tvl.change_1d_pct,
            },
        )

    def list_alerts(self, limit: int = 50, alert_type: str | None = None) -> list[dict]:
        query = self.db.query(AlertRecord).order_by(AlertRecord.created_at.desc())
        if alert_type:
            query = query.filter(AlertRecord.alert_type == alert_type)
        records = query.limit(limit).all()
        return [
            {
                "id": r.id,
                "alert_type": r.alert_type,
                "severity": r.severity,
                "message": r.message,
                "dispatched": r.dispatched,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in records
        ]
