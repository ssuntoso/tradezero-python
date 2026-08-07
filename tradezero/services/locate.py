from __future__ import annotations

from tradezero.http.http_client import HTTPClient
from tradezero.models.locates import (
	LocateAcceptRequest,
	LocateActionResponse,
	LocateHistoryResponse,
	LocateInventoryResponse,
	LocateQuoteRequest,
	LocateSellRequest,
)


class LocateService:
	"""TradeZero locate endpoints."""

	def __init__(self, http_client: HTTPClient):
		self._http = http_client

	def locate_quote(self, request: LocateQuoteRequest) -> LocateActionResponse:
		"""POST /v1/api/accounts/locates/quote"""
		payload = self._http.post("/v1/api/accounts/locates/quote", json_body=request.to_api())
		if not isinstance(payload, dict):
			payload = {}
		return LocateActionResponse.from_api(payload)

	def accept_locate_quote(self, request: LocateAcceptRequest) -> LocateActionResponse:
		"""POST /v1/api/accounts/locates/accept"""
		payload = self._http.post("/v1/api/accounts/locates/accept", json_body=request.to_api())
		if not isinstance(payload, dict):
			payload = {}
		return LocateActionResponse.from_api(payload)

	def cancel_locate_quote(self, account_id: str, quote_req_id: str) -> LocateActionResponse:
		"""DELETE /v1/api/accounts/locates/cancel/accounts/:accountId/quoteReqID/:quoteReqID"""
		payload = self._http.delete(
			f"/v1/api/accounts/locates/cancel/accounts/{account_id}/quoteReqID/{quote_req_id}"
		)
		if not isinstance(payload, dict):
			payload = {}
		return LocateActionResponse.from_api(payload)

	def sell_locate_for_credit(self, request: LocateSellRequest) -> LocateActionResponse:
		"""POST /v1/api/accounts/locates/sell"""
		payload = self._http.post("/v1/api/accounts/locates/sell", json_body=request.to_api())
		if not isinstance(payload, dict):
			payload = {}
		return LocateActionResponse.from_api(payload)

	def get_locates_inventory(self, account_id: str) -> LocateInventoryResponse:
		"""GET /v1/api/accounts/:accountId/locates/inventory"""
		payload = self._http.get(f"/v1/api/accounts/{account_id}/locates/inventory")
		if not isinstance(payload, dict):
			payload = {}
		return LocateInventoryResponse.from_api(payload)

	def get_locates_history(self, account_id: str) -> LocateHistoryResponse:
		"""GET /v1/api/accounts/:accountId/locates/history"""
		payload = self._http.get(f"/v1/api/accounts/{account_id}/locates/history")
		if not isinstance(payload, dict):
			payload = {}
		return LocateHistoryResponse.from_api(payload)