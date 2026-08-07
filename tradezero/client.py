from __future__ import annotations

from tradezero.config import TradeZeroConfig
from tradezero.http.http_client import HTTPClient
from tradezero.services.accounts import AccountsService
from tradezero.services.cash import CashService
from tradezero.services.locate import LocateService
from tradezero.services.orders import OrdersService
from tradezero.services.positions import PositionsService


class TradeZeroClient:
	"""Entry point for the TradeZero SDK."""

	def __init__(self, config: TradeZeroConfig):
		self._config = config
		self._http = HTTPClient(config)
		self.accounts = AccountsService(self._http)
		self.cash = CashService(self._http)
		self.positions = PositionsService(self._http)
		self.orders = OrdersService(self._http)
		self.locates = LocateService(self._http)

	@property
	def config(self) -> TradeZeroConfig:
		return self._config

	@classmethod
	def from_env(cls) -> "TradeZeroClient":
		return cls(TradeZeroConfig.from_env())
