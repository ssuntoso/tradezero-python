from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tradezero.models._coerce import to_float, to_int, to_str


@dataclass(frozen=True)
class LocateQuoteRequest:
	account: str
	quantity: int
	quote_req_id: str
	symbol: str

	def to_api(self) -> dict[str, Any]:
		return {
			"account": self.account,
			"quantity": self.quantity,
			"quoteReqID": self.quote_req_id,
			"symbol": self.symbol,
		}


@dataclass(frozen=True)
class LocateAcceptRequest:
	account_id: str
	quote_req_id: str

	def to_api(self) -> dict[str, Any]:
		return {
			"accountId": self.account_id,
			"quoteReqID": self.quote_req_id,
		}


@dataclass(frozen=True)
class LocateSellRequest:
	account: str
	locate_type: str
	quantity: int
	quote_req_id: str
	symbol: str

	def to_api(self) -> dict[str, Any]:
		return {
			"account": self.account,
			"locateType": self.locate_type,
			"quantity": self.quantity,
			"quoteReqID": self.quote_req_id,
			"symbol": self.symbol,
		}


@dataclass(frozen=True)
class LocateActionResponse:
	message: str
	raw: dict[str, Any]

	@classmethod
	def from_api(cls, payload: dict[str, Any]) -> "LocateActionResponse":
		message = (
			payload.get("message")
			or payload.get("locateQuoteSent")
			or payload.get("locateAcceptSent")
			or payload.get("locateSellbackSent")
		)
		return cls(message=to_str(message), raw=payload)


@dataclass(frozen=True)
class LocateRecord:
	quote_req_id: str
	symbol: str
	locate_type: str
	locate_status: int
	quantity: int
	available_quantity: int
	rate: float
	text: str
	raw: dict[str, Any]

	@classmethod
	def from_api(cls, payload: dict[str, Any]) -> "LocateRecord":
		return cls(
			quote_req_id=to_str(payload.get("quoteReqID")),
			symbol=to_str(payload.get("symbol")),
			locate_type=to_str(payload.get("locateType")),
			locate_status=to_int(payload.get("locateStatus")),
			quantity=to_int(payload.get("quantity")),
			available_quantity=to_int(payload.get("availableQuantity")),
			rate=to_float(payload.get("rate") or payload.get("locateRate")),
			text=to_str(payload.get("text")),
			raw=payload,
		)


@dataclass(frozen=True)
class LocateInventoryResponse:
	locate_inventory: list[LocateRecord]

	@classmethod
	def from_api(cls, payload: dict[str, Any]) -> "LocateInventoryResponse":
		inventory = payload.get("locateInventory")
		rows: list[LocateRecord] = []
		if isinstance(inventory, list):
			rows = [LocateRecord.from_api(item) for item in inventory if isinstance(item, dict)]
		return cls(locate_inventory=rows)


@dataclass(frozen=True)
class LocateHistoryResponse:
	locate_history: list[LocateRecord]

	@classmethod
	def from_api(cls, payload: dict[str, Any]) -> "LocateHistoryResponse":
		history = payload.get("locateHistory")
		rows: list[LocateRecord] = []
		if isinstance(history, list):
			rows = [LocateRecord.from_api(item) for item in history if isinstance(item, dict)]
		return cls(locate_history=rows)