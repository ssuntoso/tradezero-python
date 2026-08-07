from __future__ import annotations

from typing import Any

from tradezero.http.http_client import HTTPClient
from tradezero.models.cash import CashTransactionsPage


class CashService:
	"""TradeZero cash endpoints."""

	def __init__(self, http_client: HTTPClient):
		self._http = http_client

	def get_cash_transactions(
		self,
		account_id: str,
		start_date: str,
		*,
		number_of_days: int | None = None,
		offset: int | None = None,
		limit: int | None = None,
	) -> CashTransactionsPage:
		"""GET /v1/api/accounts/:accountId/cash-transactions/start-date/:startDate"""
		params: dict[str, Any] = {}
		if number_of_days is not None:
			params["numberOfDays"] = number_of_days
		if offset is not None:
			params["offset"] = offset
		if limit is not None:
			params["limit"] = limit

		payload = self._http.get(
			f"/v1/api/accounts/{account_id}/cash-transactions/start-date/{start_date}",
			params=params or None,
		)
		if not isinstance(payload, dict):
			payload = {}
		return CashTransactionsPage.from_api(payload)