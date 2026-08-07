from __future__ import annotations

from tradezero.http.http_client import HTTPClient
from tradezero.models.positions import ClosedPositionsResponse, PositionsResponse


class PositionsService:
	"""TradeZero positions endpoints."""

	def __init__(self, http_client: HTTPClient):
		self._http = http_client

	def get_positions(self, account_id: str) -> PositionsResponse:
		"""GET /v1/api/accounts/:accountId/positions"""
		payload = self._http.get(f"/v1/api/accounts/{account_id}/positions")
		if not isinstance(payload, dict):
			payload = {}
		return PositionsResponse.from_api(payload)

	def get_closed_positions(self, account_id: str) -> ClosedPositionsResponse:
		"""GET /v1/api/accounts/:accountId/positions/closed"""
		payload = self._http.get(f"/v1/api/accounts/{account_id}/positions/closed")
		if not isinstance(payload, dict):
			payload = {}
		return ClosedPositionsResponse.from_api(payload)