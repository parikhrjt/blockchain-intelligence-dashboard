"""Email alert stub — logs intent without sending real email."""

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def dispatch_email(alert_type: str, severity: str, message: str) -> bool:
    """Stub email dispatcher — logs what would be sent."""
    settings = get_settings()
    if not settings.alerts_email_enabled:
        return False

    recipient = settings.alert_email_to or "alerts@example.com"
    logger.info(
        "email_alert_stub",
        to=recipient,
        subject=f"[{severity.upper()}] Blockchain Alert: {alert_type}",
        body=message,
    )
    return True
