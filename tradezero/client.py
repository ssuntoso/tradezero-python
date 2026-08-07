from __future__ import annotations

from tradezero.config import TradeZeroConfig
from tradezero.http.http_client import HTTPClient
from tradezero.services.accounts import AccountsService


class TradeZeroClient:
	"""Entry point for the TradeZero SDK."""

	def __init__(self, config: TradeZeroConfig):
		self._config = config
		self._http = HTTPClient(config)
		self.accounts = AccountsService(self._http)

	@property
	def config(self) -> TradeZeroConfig:
		return self._config

	@classmethod
	def from_env(cls) -> "TradeZeroClient":
		return cls(TradeZeroConfig.from_env())
