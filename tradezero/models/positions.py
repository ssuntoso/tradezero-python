from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tradezero.models._coerce import to_float, to_int, to_str


@dataclass(frozen=True)
class Position:
	position_id: str
	symbol: str
	traded_symbol: str
	quantity: int
	average_price: float
	market_value: float
	unrealized_pnl: float
	realized_pnl: float
	raw: dict[str, Any]

	@classmethod
	def from_api(cls, payload: dict[str, Any]) -> "Position":
		return cls(
			position_id=to_str(payload.get("positionId") or payload.get("id")),
			symbol=to_str(payload.get("symbol")),
			traded_symbol=to_str(payload.get("tradedSymbol")),
			quantity=to_int(payload.get("quantity")),
			average_price=to_float(payload.get("averagePrice") or payload.get("avgPrice")),
			market_value=to_float(payload.get("marketValue")),
			unrealized_pnl=to_float(payload.get("unrealizedPnl")),
			realized_pnl=to_float(payload.get("realizedPnl")),
			raw=payload,
		)


@dataclass(frozen=True)
class PositionsResponse:
	positions: list[Position]

	@classmethod
	def from_api(cls, payload: dict[str, Any]) -> "PositionsResponse":
		positions = payload.get("positions")
		rows: list[Position] = []
		if isinstance(positions, list):
			rows = [Position.from_api(item) for item in positions if isinstance(item, dict)]
		return cls(positions=rows)


@dataclass(frozen=True)
class ClosedPositionsResponse:
	closed_positions: list[Position]

	@classmethod
	def from_api(cls, payload: dict[str, Any]) -> "ClosedPositionsResponse":
		positions = payload.get("closedPositions")
		rows: list[Position] = []
		if isinstance(positions, list):
			rows = [Position.from_api(item) for item in positions if isinstance(item, dict)]
		return cls(closed_positions=rows)