from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tradezero.models._coerce import to_float, to_str


@dataclass(frozen=True)
class CashTransaction:
	transaction_id: str
	transaction_date: str
	transaction_type: str
	amount: float
	balance: float
	description: str
	raw: dict[str, Any]

	@classmethod
	def from_api(cls, payload: dict[str, Any]) -> "CashTransaction":
		return cls(
			transaction_id=to_str(payload.get("id") or payload.get("transactionId")),
			transaction_date=to_str(payload.get("date") or payload.get("transactionDate")),
			transaction_type=to_str(payload.get("type") or payload.get("transactionType")),
			amount=to_float(payload.get("amount")),
			balance=to_float(payload.get("balance")),
			description=to_str(payload.get("description")),
			raw=payload,
		)


@dataclass(frozen=True)
class CashTransactionsPage:
	cash_history: list[CashTransaction]
	pagination: dict[str, Any]

	@classmethod
	def from_api(cls, payload: dict[str, Any]) -> "CashTransactionsPage":
		history = payload.get("cashHistory")
		pagination = payload.get("pagination")
		rows: list[CashTransaction] = []
		if isinstance(history, list):
			rows = [
				CashTransaction.from_api(item)
				for item in history
				if isinstance(item, dict)
			]
		return cls(
			cash_history=rows,
			pagination=pagination if isinstance(pagination, dict) else {},
		)