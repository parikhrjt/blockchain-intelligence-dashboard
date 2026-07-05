"""Alert endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.alerts.service import AlertService
from app.analytics.spike_detector import SpikeDetector
from app.api.schemas import AlertResponse, AlertsListResponse
from app.db.session import get_db

router = APIRouter()


@router.get("/alerts", response_model=AlertsListResponse)
async def list_alerts(
    db: Session = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=200),
    alert_type: str | None = Query(default=None),
    include_risk_signals: bool = Query(default=True),
) -> AlertsListResponse:
    service = AlertService(db)
    alerts = [AlertResponse(**a) for a in service.list_alerts(limit=limit, alert_type=alert_type)]
    risk_signals = SpikeDetector(db).risk_signals() if include_risk_signals else []
    return AlertsListResponse(alerts=alerts, risk_signals=risk_signals)
