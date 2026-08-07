from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, replace
from typing import Callable

from tradezero.client import TradeZeroClient
from tradezero.enums import OpenClose, OrderSide, OrderType, SecurityType, TimeInForce
from tradezero.exceptions import TradeZeroError
from tradezero.models.locates import (
	LocateAcceptRequest,
	LocateQuoteRequest,
	LocateRecord,
	LocateSellRequest,
)
from tradezero.models.orders import Order, OrderRequest


OFFERED_STATUS = 65
EXPIRED_STATUS = 67


class ShortLocateError(TradeZeroError):
	"""Raised when the short-locate workflow cannot complete."""


@dataclass(frozen=True)
class ShortLocateResult:
	"""Outcome of a completed short-locate workflow."""

	quote_req_id: str
	easy_to_borrow: bool
	accepted_record: LocateRecord | None = None
	accepted_locate_type: str | None = None
	alternative_record: LocateRecord | None = None
	inventory_record: LocateRecord | None = None
	order: Order | None = None


class ShortLocateWorkflow:
	"""High-level helper that walks through the TradeZero short-locate lifecycle."""

	def __init__(self, client: TradeZeroClient):
		self._client = client

	def execute(
		self,
		account_id: str,
		symbol: str,
		quantity: int,
		*,
		quote_req_id: str | None = None,
		poll_interval: float = 1.0,
		max_wait: float = 30.0,
		prefer_single_use: bool = True,
		accept_timeout: float = 30.0,
		inventory_timeout: float = 30.0,
		on_status: Callable[[str], None] | None = None,
	) -> ShortLocateResult:
		"""
		Run the full short-locate workflow for a symbol.

		Steps:
			1. Check easy-to-borrow. If true, return immediately.
			2. Request a locate quote.
			3. Poll /locates/history until an offer appears or timeout.
			4. Accept the priced quote within the 30-second window.
			5. Poll /locates/inventory until the locate is available.

		Args:
			account_id: TradeZero account identifier.
			symbol: Symbol to locate.
			quantity: Number of shares to locate.
			quote_req_id: Optional client-generated quote request id. A UUID is generated if omitted.
			poll_interval: Seconds between history/inventory polls.
			max_wait: Maximum seconds to wait for the history row to appear.
			prefer_single_use: When a Reg SHO threshold symbol returns two offers,
				prefer the `.SU` Single Use row over the Pre-Borrow row.
			accept_timeout: Maximum seconds to wait for a priced offer before giving up.
			inventory_timeout: Maximum seconds to wait for inventory to reflect the accepted locate.
			on_status: Optional callback receiving human-readable status updates.

		Returns:
			ShortLocateResult with the accepted record and inventory record.

		Raises:
			ShortLocateError: When a step cannot be completed in time or the API rejects the request.
		"""
		quote_req_id = quote_req_id or _generate_quote_req_id()
		self._status(on_status, f"Starting locate workflow for {symbol} ({quote_req_id})")

		etb = self._client.orders.is_easy_to_borrow(account_id, symbol)
		if etb.is_easy_to_borrow:
			self._status(on_status, f"{symbol} is easy-to-borrow; no locate required")
			return ShortLocateResult(
				quote_req_id=quote_req_id,
				easy_to_borrow=True,
			)

		self._status(on_status, f"{symbol} is not easy-to-borrow; requesting locate quote")
		quote_ack = self._client.locates.locate_quote(
			LocateQuoteRequest(
				account=account_id,
				quantity=quantity,
				quote_req_id=quote_req_id,
				symbol=symbol,
			)
		)
		if not quote_ack.message:
			raise ShortLocateError("Locate quote request was not acknowledged by the API.")

		self._status(on_status, f"Quote requested; polling history for {quote_req_id}")
		offers = self._poll_for_offers(
			account_id=account_id,
			quote_req_id=quote_req_id,
			poll_interval=poll_interval,
			max_wait=max_wait,
			accept_timeout=accept_timeout,
			on_status=on_status,
		)

		chosen, alternative = self._select_offer(offers, quote_req_id, prefer_single_use)
		self._status(
			on_status,
			f"Selected {chosen.locate_type or 'offer'} at rate {chosen.rate} "
			f"(status={chosen.locate_status})",
		)

		accept_ack = self._client.locates.accept_locate_quote(
			LocateAcceptRequest(account_id=account_id, quote_req_id=chosen.quote_req_id)
		)
		if not accept_ack.message:
			raise ShortLocateError("Locate accept request was not acknowledged by the API.")

		self._status(on_status, f"Accepted {chosen.quote_req_id}; waiting for inventory")
		inventory_record = self._poll_inventory(
			account_id=account_id,
			quote_req_id=chosen.quote_req_id,
			poll_interval=poll_interval,
			inventory_timeout=inventory_timeout,
			on_status=on_status,
		)

		return ShortLocateResult(
			quote_req_id=quote_req_id,
			easy_to_borrow=False,
			accepted_record=chosen,
			accepted_locate_type=chosen.locate_type,
			alternative_record=alternative,
			inventory_record=inventory_record,
		)

	def sell_unused(
		self,
		account_id: str,
		quote_req_id: str,
		symbol: str,
		locate_type: str,
		quantity: int,
	) -> None:
		"""
		Credit back unused locate shares.

		This is the optional sixth step in the short-locate lifecycle.
		"""
		ack = self._client.locates.sell_locate_for_credit(
			LocateSellRequest(
				account=account_id,
				locate_type=locate_type,
				quantity=quantity,
				quote_req_id=quote_req_id,
				symbol=symbol,
			)
		)
		if not ack.message:
			raise ShortLocateError("Locate sell-back request was not acknowledged by the API.")

	def place_short_sell_order(
		self,
		account_id: str,
		symbol: str,
		quantity: int,
		*,
		order_type: str = OrderType.MARKET,
		time_in_force: str = TimeInForce.DAY,
		security_type: str = SecurityType.STOCK,
		limit_price: float | None = None,
		stop_price: float | None = None,
		route: str | None = None,
		client_order_id: str | None = None,
	) -> Order:
		"""
		Place a short-sell order for the located shares.

		This order uses side ``Sell`` and open/close ``Open``. It is the caller's
		responsibility to ensure the locate workflow has completed (or that the
		symbol is easy-to-borrow) before calling this method.
		"""
		order = OrderRequest(
			order_quantity=quantity,
			order_type=order_type,
			security_type=security_type,
			symbol=symbol,
			time_in_force=time_in_force,
			side=OrderSide.SELL,
			open_close=OpenClose.OPEN,
			limit_price=limit_price,
			stop_price=stop_price,
			route=route,
			client_order_id=client_order_id,
		)
		return self._client.orders.create_order(account_id, order)

	def execute_and_short(
		self,
		account_id: str,
		symbol: str,
		quantity: int,
		*,
		order_type: str = OrderType.MARKET,
		time_in_force: str = TimeInForce.DAY,
		security_type: str = SecurityType.STOCK,
		limit_price: float | None = None,
		stop_price: float | None = None,
		route: str | None = None,
		client_order_id: str | None = None,
		**locate_kwargs: object,
	) -> ShortLocateResult:
		"""
		Run the short-locate workflow and then initiate a short-sell order.

		Keyword arguments not listed below are forwarded to :meth:`execute`.
		"""
		result = self.execute(
			account_id=account_id,
			symbol=symbol,
			quantity=quantity,
			**locate_kwargs,  # type: ignore[arg-type]
		)
		order = self.place_short_sell_order(
			account_id=account_id,
			symbol=symbol,
			quantity=quantity,
			order_type=order_type,
			time_in_force=time_in_force,
			security_type=security_type,
			limit_price=limit_price,
			stop_price=stop_price,
			route=route,
			client_order_id=client_order_id,
		)
		return replace(result, order=order)

	def _poll_for_offers(
		self,
		account_id: str,
		quote_req_id: str,
		poll_interval: float,
		max_wait: float,
		accept_timeout: float,
		on_status: Callable[[str], None] | None,
	) -> list[LocateRecord]:
		deadline = time.monotonic() + min(max_wait, accept_timeout)
		while time.monotonic() < deadline:
			history = self._client.locates.get_locates_history(account_id)
			matches = [
				row
				for row in history.locate_history
				if row.quote_req_id == quote_req_id
				or row.quote_req_id.startswith(f"{quote_req_id}.")
			]
			offers = [row for row in matches if row.locate_status == OFFERED_STATUS]
			if offers:
				return offers

			expired = [row for row in matches if row.locate_status == EXPIRED_STATUS]
			if expired and len(expired) == len(matches):
				raise ShortLocateError(
					f"All locate offers expired for {quote_req_id} before acceptance."
				)

			self._status(on_status, "Waiting for locate offer...")
			time.sleep(poll_interval)

		raise ShortLocateError(
			f"Timed out waiting for a priced locate offer for {quote_req_id}."
		)

	def _select_offer(
		self,
		offers: list[LocateRecord],
		quote_req_id: str,
		prefer_single_use: bool,
	) -> tuple[LocateRecord, LocateRecord | None]:
		pre_borrow = next(
			(row for row in offers if row.quote_req_id == quote_req_id),
			None,
		)
		single_use = next(
			(row for row in offers if row.quote_req_id == f"{quote_req_id}.SU"),
			None,
		)

		if prefer_single_use and single_use:
			return single_use, pre_borrow
		if pre_borrow:
			return pre_borrow, single_use
		if single_use:
			return single_use, None
		return offers[0], None

	def _poll_inventory(
		self,
		account_id: str,
		quote_req_id: str,
		poll_interval: float,
		inventory_timeout: float,
		on_status: Callable[[str], None] | None,
	) -> LocateRecord:
		deadline = time.monotonic() + inventory_timeout
		while time.monotonic() < deadline:
			inventory = self._client.locates.get_locates_inventory(account_id)
			match = next(
				(row for row in inventory.locate_inventory if row.quote_req_id == quote_req_id),
				None,
			)
			if match is not None:
				self._status(
					on_status,
					f"Inventory confirmed: {match.available_quantity} shares available",
				)
				return match

			self._status(on_status, "Waiting for inventory to update...")
			time.sleep(poll_interval)

		raise ShortLocateError(
			f"Timed out waiting for locate inventory to reflect accepted quote {quote_req_id}."
		)

	def _status(
		self,
		on_status: Callable[[str], None] | None,
		message: str,
	) -> None:
		if on_status is not None:
			on_status(message)


def _generate_quote_req_id() -> str:
	return uuid.uuid4().hex[:16]


def short_sell_locate(
	client: TradeZeroClient,
	account_id: str,
	symbol: str,
	quantity: int,
	**kwargs: object,
) -> ShortLocateResult:
	"""
	Convenience extension function that runs ShortLocateWorkflow.execute().

	Keyword arguments are forwarded to ShortLocateWorkflow.execute().
	"""
	workflow = ShortLocateWorkflow(client)
	return workflow.execute(
		account_id=account_id,
		symbol=symbol,
		quantity=quantity,
		**kwargs,  # type: ignore[arg-type]
	)


def short_sell_locate_and_short(
	client: TradeZeroClient,
	account_id: str,
	symbol: str,
	quantity: int,
	**kwargs: object,
) -> ShortLocateResult:
	"""
	Convenience extension function that runs ShortLocateWorkflow.execute_and_short().

	Keyword arguments are forwarded to ShortLocateWorkflow.execute_and_short().
	"""
	workflow = ShortLocateWorkflow(client)
	return workflow.execute_and_short(
		account_id=account_id,
		symbol=symbol,
		quantity=quantity,
		**kwargs,  # type: ignore[arg-type]
	)
