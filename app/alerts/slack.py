"""Mock Slack webhook alert dispatcher."""

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def dispatch_slack(alert_type: str, severity: str, message: str) -> bool:
    """Send alert to Slack webhook (mock/stub when URL not configured)."""
    settings = get_settings()
    if not settings.alerts_slack_enabled or not settings.slack_webhook_url:
        logger.info("slack_alert_stub", alert_type=alert_type, severity=severity, message=message)
        return True

    payload = {
        "text": f"[{severity.upper()}] {alert_type}: {message}",
    }
    try:
        with httpx.Client(timeout=10) as client:
            response = client.post(settings.slack_webhook_url, json=payload)
            response.raise_for_status()
        logger.info("slack_alert_sent", alert_type=alert_type)
        return True
    except httpx.HTTPError as exc:
        logger.error("slack_alert_failed", error=str(exc))
        return False
