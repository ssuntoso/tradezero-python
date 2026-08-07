from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


def _to_float(value: Any, default: float = 0.0) -> float:
	try:
		return float(value)
	except (TypeError, ValueError):
		return default


def _to_int(value: Any, default: int = 0) -> int:
	try:
		return int(value)
	except (TypeError, ValueError):
		return default


@dataclass(frozen=True)
class Account:
	"""Account payload returned by /v1/api/account/:accountId and /v1/api/accounts."""

	account: str
	account_status: str
	available_cash: float
	buying_power: float
	equity: float
	leverage: float
	opt_contracts_traded: int
	opt_level: int
	option_cash_total_balance: float
	option_trading_level: int
	overnight_bp: float
	realized: float
	shares_traded: int
	sod_equity: float
	total_commissions: float
	total_locate_costs: float
	used_leverage: float

	@classmethod
	def from_api(cls, payload: dict[str, Any]) -> "Account":
		return cls(
			account=str(payload.get("account", "")),
			account_status=str(payload.get("accountStatus", "")),
			available_cash=_to_float(payload.get("availableCash")),
			buying_power=_to_float(payload.get("buyingPower")),
			equity=_to_float(payload.get("equity")),
			leverage=_to_float(payload.get("leverage")),
			opt_contracts_traded=_to_int(payload.get("optContractsTraded")),
			opt_level=_to_int(payload.get("optLevel")),
			option_cash_total_balance=_to_float(payload.get("optionCashTotalBalance")),
			option_trading_level=_to_int(payload.get("optionTradingLevel")),
			overnight_bp=_to_float(payload.get("overnightBp")),
			realized=_to_float(payload.get("realized")),
			shares_traded=_to_int(payload.get("sharesTraded")),
			sod_equity=_to_float(payload.get("sodEquity")),
			total_commissions=_to_float(payload.get("totalCommissions")),
			total_locate_costs=_to_float(payload.get("totalLocateCosts")),
			used_leverage=_to_float(payload.get("usedLeverage")),
		)


@dataclass(frozen=True)
class AccountPnl:
	"""Account values and P&L payload from /v1/api/accounts/:accountId/pnl."""

	account_value: float
	allowed_leverage: float
	available_cash: float
	day_pnl: float
	day_realized: float
	day_unrealized: float
	equity_ratio: float
	exposure: float
	option_cash_used: float
	pnl: list[dict[str, Any]] = field(default_factory=list)
	shares_traded: int = 0
	total_unrealized: float = 0.0
	used_leverage: float = 0.0

	@classmethod
	def from_api(cls, payload: dict[str, Any]) -> "AccountPnl":
		pnl_payload = payload.get("pnl", [])
		normalized_pnl = pnl_payload if isinstance(pnl_payload, list) else []

		return cls(
			account_value=_to_float(payload.get("accountValue")),
			allowed_leverage=_to_float(payload.get("allowedLeverage")),
			available_cash=_to_float(payload.get("availableCash")),
			day_pnl=_to_float(payload.get("dayPnl")),
			day_realized=_to_float(payload.get("dayRealized")),
			day_unrealized=_to_float(payload.get("dayUnrealized")),
			equity_ratio=_to_float(payload.get("equityRatio")),
			exposure=_to_float(payload.get("exposure")),
			option_cash_used=_to_float(payload.get("optionCashUsed")),
			pnl=normalized_pnl,
			shares_traded=_to_int(payload.get("sharesTraded")),
			total_unrealized=_to_float(payload.get("totalUnrealized")),
			used_leverage=_to_float(payload.get("usedLeverage")),
		)
