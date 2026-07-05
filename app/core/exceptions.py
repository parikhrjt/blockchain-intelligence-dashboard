"""Application-specific exception hierarchy."""

from typing import Any


class AppError(Exception):
    """Base application error."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class APIClientError(AppError):
    """Raised when an external API call fails."""


class IngestionError(AppError):
    """Raised when data ingestion fails."""


class AnalyticsError(AppError):
    """Raised when analytics computation fails."""


class ValidationError(AppError):
    """Raised when input validation fails."""
