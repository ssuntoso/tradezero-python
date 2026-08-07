from __future__ import annotations

from typing import Any

from tradezero.http.http_client import HTTPClient
from tradezero.models.account import Account, AccountPnl


class AccountsService:
	"""TradeZero account endpoints."""

	def __init__(self, http_client: HTTPClient):
		self._http = http_client

	def list_accounts(self) -> list[Account]:
		"""GET /v1/api/accounts"""
		payload = self._http.get("/v1/api/accounts")
		items: list[dict[str, Any]] = []

		if isinstance(payload, list):
			items = [item for item in payload if isinstance(item, dict)]
		elif isinstance(payload, dict):
			accounts = payload.get("accounts")
			if isinstance(accounts, list):
				items = [item for item in accounts if isinstance(item, dict)]

		if not items:
			return []
        
		return [
			Account.from_api(item)
			for item in items
		]

	def get_account(self, account_id: str) -> Account:
		"""GET /v1/api/account/:accountId"""
		payload = self._http.get(f"/v1/api/account/{account_id}")
		if not isinstance(payload, dict):
			payload = {}
		return Account.from_api(payload)

	def get_account_pnl(self, account_id: str) -> AccountPnl:
		"""GET /v1/api/accounts/:accountId/pnl"""
		payload = self._http.get(f"/v1/api/accounts/{account_id}/pnl")
		if not isinstance(payload, dict):
			payload = {}
		return AccountPnl.from_api(payload)
