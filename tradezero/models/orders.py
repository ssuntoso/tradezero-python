from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tradezero.models._coerce import to_float, to_int, to_str


@dataclass(frozen=True)
class OrderLegRequest:
	open_close: str
	ratio: int
	side: str
	symbol: str

	def to_api(self) -> dict[str, Any]:
		return {
			"openClose": self.open_close,
			"ratio": self.ratio,
			"side": self.side,
			"symbol": self.symbol,
		}


@dataclass(frozen=True)
class OrderRequest:
	order_quantity: int
	order_type: str
	security_type: str
	symbol: str
	time_in_force: str
	client_order_id: str | None = None
	route: str | None = None
	side: str | None = None
	limit_price: float | None = None
	stop_price: float | None = None
	open_close: str | None = None
	legs: list[OrderLegRequest] = field(default_factory=list)

	def to_api(self) -> dict[str, Any]:
		payload: dict[str, Any] = {
			"orderQuantity": self.order_quantity,
			"orderType": self.order_type,
			"securityType": self.security_type,
			"symbol": self.symbol,
			"timeInForce": self.time_in_force,
		}

		if self.client_order_id is not None:
			payload["clientOrderId"] = self.client_order_id
		if self.route is not None:
			payload["route"] = self.route
		if self.side is not None:
			payload["side"] = self.side
		if self.limit_price is not None:
			payload["limitPrice"] = self.limit_price
		if self.stop_price is not None:
			payload["stopPrice"] = self.stop_price
		if self.open_close is not None:
			payload["openClose"] = self.open_close
		if self.legs:
			payload["legs"] = [leg.to_api() for leg in self.legs]

		return payload


@dataclass(frozen=True)
class Order:
	order_id: str
	client_order_id: str
	order_status: str
	symbol: str
	traded_symbol: str
	side: str
	open_close: str
	order_type: str
	security_type: str
	time_in_force: str
	route: str
	order_quantity: int
	filled_quantity: int
	remaining_quantity: int
	limit_price: float
	stop_price: float
	average_fill_price: float
	text: str
	start_time: str
	last_updated: str
	raw: dict[str, Any]

	@classmethod
	def from_api(cls, payload: dict[str, Any]) -> "Order":
		return cls(
			order_id=to_str(payload.get("orderId") or payload.get("id")),
			client_order_id=to_str(payload.get("clientOrderId")),
			order_status=to_str(payload.get("orderStatus")),
			symbol=to_str(payload.get("symbol")),
			traded_symbol=to_str(payload.get("tradedSymbol")),
			side=to_str(payload.get("side")),
			open_close=to_str(payload.get("openClose")),
			order_type=to_str(payload.get("orderType")),
			security_type=to_str(payload.get("securityType")),
			time_in_force=to_str(payload.get("timeInForce")),
			route=to_str(payload.get("route")),
			order_quantity=to_int(payload.get("orderQuantity")),
			filled_quantity=to_int(payload.get("filledQuantity")),
			remaining_quantity=to_int(payload.get("remainingQuantity")),
			limit_price=to_float(payload.get("limitPrice")),
			stop_price=to_float(payload.get("stopPrice")),
			average_fill_price=to_float(payload.get("avgFillPrice") or payload.get("averageFillPrice")),
			text=to_str(payload.get("text")),
			start_time=to_str(payload.get("startTime")),
			last_updated=to_str(payload.get("lastUpdated")),
			raw=payload,
		)


@dataclass(frozen=True)
class HistoricalOrder:
	trade_id: str
	order_id: str
	client_order_id: str
	symbol: str
	traded_symbol: str
	side: str
	quantity: int
	price: float
	commission: float
	total_fees: float
	net_proceeds: float
	start_time: str
	raw: dict[str, Any]

	@classmethod
	def from_api(cls, payload: dict[str, Any]) -> "HistoricalOrder":
		return cls(
			trade_id=to_str(payload.get("tradeId")),
			order_id=to_str(payload.get("orderId") or payload.get("id")),
			client_order_id=to_str(payload.get("clientOrderId")),
			symbol=to_str(payload.get("symbol")),
			traded_symbol=to_str(payload.get("tradedSymbol")),
			side=to_str(payload.get("side")),
			quantity=to_int(payload.get("quantity") or payload.get("orderQuantity")),
			price=to_float(payload.get("price")),
			commission=to_float(payload.get("commission")),
			total_fees=to_float(payload.get("totalFees")),
			net_proceeds=to_float(payload.get("netProceeds")),
			start_time=to_str(payload.get("startTime")),
			raw=payload,
		)


@dataclass(frozen=True)
class TradingHistoryPage:
	trading_history: list[HistoricalOrder]
	pagination: dict[str, Any]

	@classmethod
	def from_api(cls, payload: dict[str, Any]) -> "TradingHistoryPage":
		history = payload.get("tradingHistory")
		pagination = payload.get("pagination")
		rows: list[HistoricalOrder] = []
		if isinstance(history, list):
			rows = [
				HistoricalOrder.from_api(item)
				for item in history
				if isinstance(item, dict)
			]
		return cls(
			trading_history=rows,
			pagination=pagination if isinstance(pagination, dict) else {},
		)


@dataclass(frozen=True)
class Route:
	name: str
	security_type: str
	order_types: list[str]
	time_in_force: list[str]
	raw: dict[str, Any]

	@classmethod
	def from_api(cls, payload: dict[str, Any]) -> "Route":
		order_types_payload = payload.get("orderTypes")
		tif_payload = payload.get("timeInForce")
		order_types = [str(v) for v in order_types_payload] if isinstance(order_types_payload, list) else []
		tif_values = [str(v) for v in tif_payload] if isinstance(tif_payload, list) else []
		return cls(
			name=to_str(payload.get("route") or payload.get("name")),
			security_type=to_str(payload.get("securityType")),
			order_types=order_types,
			time_in_force=tif_values,
			raw=payload,
		)


@dataclass(frozen=True)
class RoutesResponse:
	routes: list[Route]

	@classmethod
	def from_api(cls, payload: dict[str, Any]) -> "RoutesResponse":
		routes = payload.get("routes")
		rows: list[Route] = []
		if isinstance(routes, list):
			rows = [Route.from_api(item) for item in routes if isinstance(item, dict)]
		return cls(routes=rows)


@dataclass(frozen=True)
class EasyToBorrowResponse:
	is_easy_to_borrow: bool

	@classmethod
	def from_api(cls, payload: dict[str, Any]) -> "EasyToBorrowResponse":
		return cls(is_easy_to_borrow=bool(payload.get("isEasyToBorrow", False)))


@dataclass(frozen=True)
class CancelAllOrdersResponse:
	message: str
	raw: dict[str, Any]

	@classmethod
	def from_api(cls, payload: dict[str, Any]) -> "CancelAllOrdersResponse":
		return cls(message=to_str(payload.get("message")), raw=payload)