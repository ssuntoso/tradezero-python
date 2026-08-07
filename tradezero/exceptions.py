from __future__ import annotations

from typing import Any


__all__ = [
    "TradeZeroError",
    "ConfigurationError",
    "NetworkError",
    "APIError",
    "BadRequestError",
    "AuthenticationError",
    "PermissionDeniedError",
    "NotFoundError",
    "ConflictError",
    "ValidationError",
    "RateLimitError",
    "ServerError",
    "ServiceUnavailableError",
    "WebSocketError",
    "WebSocketAuthenticationError",
    "WebSocketTerminatedError",
    "WebSocketInvalidDataError",
    "api_error_from_status",
    "websocket_error_from_status",
]


class TradeZeroError(Exception):
    """Base exception for all TradeZero SDK errors."""


class ConfigurationError(TradeZeroError):
    """Raised when SDK configuration is incomplete or invalid."""


class NetworkError(TradeZeroError):
    """Raised when connection failures or timeouts occur."""

    def __init__(self, message: str, *, cause: Exception | None = None):
        super().__init__(message)
        self.cause = cause


class APIError(TradeZeroError):
    """Base REST API error for HTTP status codes >= 400."""

    def __init__(self, message: str, status_code: int, response_data: dict[str, Any] | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.response_data = response_data or {}


class BadRequestError(APIError):
    """Raised on HTTP 400 when the request payload is invalid."""


class AuthenticationError(APIError):
    """Raised on HTTP 401 when API credentials are missing or invalid."""


class PermissionDeniedError(APIError):
    """Raised on HTTP 403 when credentials are valid but access is denied."""


class NotFoundError(APIError):
    """Raised on HTTP 404 when a requested resource is not found."""


class ConflictError(APIError):
    """Raised on HTTP 409 when the request conflicts with server state."""


class ValidationError(APIError):
    """Raised on HTTP 422 when semantic validation fails."""


class RateLimitError(APIError):
    """Raised on HTTP 429 Too Many Requests errors."""


class ServerError(APIError):
    """Raised on HTTP 5xx errors returned by TradeZero."""


class ServiceUnavailableError(ServerError):
    """Raised on HTTP 503 when TradeZero is temporarily unavailable."""


class WebSocketError(TradeZeroError):
    """Base WebSocket protocol error from TradeZero system messages."""

    def __init__(self, message: str, status: str, payload: dict[str, Any] | None = None):
        super().__init__(message)
        self.status = status
        self.payload = payload or {}


class WebSocketAuthenticationError(WebSocketError):
    """Raised on FAILED_AUTH system messages from WebSocket streams."""


class WebSocketTerminatedError(WebSocketError):
    """Raised on TERMINATED system messages after invalid subscriptions."""


class WebSocketInvalidDataError(WebSocketError):
    """Raised on INVALID_DATA system messages for malformed payloads."""


def _extract_error_message(response_data: dict[str, Any] | None, default: str) -> str:
    if not response_data:
        return default

    for key in ("message", "error", "detail", "title"):
        value = response_data.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()

    errors = response_data.get("errors")
    if isinstance(errors, list):
        rendered = [str(item).strip() for item in errors if str(item).strip()]
        if rendered:
            return "; ".join(rendered)

    return default


def api_error_from_status(
    status_code: int,
    response_data: dict[str, Any] | None = None,
    message: str | None = None,
) -> APIError:
    """Map HTTP status code + response body to the most specific SDK error."""
    default_message = f"TradeZero API request failed with status {status_code}."
    error_message = message or _extract_error_message(response_data, default_message)

    if status_code == 400:
        return BadRequestError(error_message, status_code, response_data)
    if status_code == 401:
        return AuthenticationError(error_message, status_code, response_data)
    if status_code == 403:
        return PermissionDeniedError(error_message, status_code, response_data)
    if status_code == 404:
        return NotFoundError(error_message, status_code, response_data)
    if status_code == 409:
        return ConflictError(error_message, status_code, response_data)
    if status_code == 422:
        return ValidationError(error_message, status_code, response_data)
    if status_code == 429:
        return RateLimitError(error_message, status_code, response_data)
    if status_code == 503:
        return ServiceUnavailableError(error_message, status_code, response_data)
    if status_code >= 500:
        return ServerError(error_message, status_code, response_data)
    return APIError(error_message, status_code, response_data)


def websocket_error_from_status(
    status: str,
    message: str | None = None,
    payload: dict[str, Any] | None = None,
) -> WebSocketError:
    """Map WebSocket `@system` status values to a specific SDK exception."""
    error_message = message or f"TradeZero WebSocket system error: {status}"
    normalized = status.strip().upper()

    if normalized == "FAILED_AUTH":
        return WebSocketAuthenticationError(error_message, normalized, payload)
    if normalized == "TERMINATED":
        return WebSocketTerminatedError(error_message, normalized, payload)
    if normalized == "INVALID_DATA":
        return WebSocketInvalidDataError(error_message, normalized, payload)
    return WebSocketError(error_message, normalized, payload)