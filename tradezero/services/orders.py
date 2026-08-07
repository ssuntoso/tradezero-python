from __future__ import annotations

from typing import Any

from tradezero.http.http_client import HTTPClient
from tradezero.models.orders import (
	CancelAllOrdersResponse,
	EasyToBorrowResponse,
	HistoricalOrder,
	Order,
	OrderRequest,
	RoutesResponse,
	TradingHistoryPage,
)


class OrdersService:
	"""TradeZero orders endpoints."""

	def __init__(self, http_client: HTTPClient):
		self._http = http_client

	def get_todays_orders(self, account_id: str) -> list[Order]:
		"""GET /v1/api/accounts/:accountId/orders"""
		payload = self._http.get(f"/v1/api/accounts/{account_id}/orders")
		if not isinstance(payload, list):
			return []
		return [Order.from_api(item) for item in payload if isinstance(item, dict)]

	def get_historical_orders(self, account_id: str, start_date: str) -> list[HistoricalOrder]:
		"""GET /v1/api/accounts/:accountId/orders/start-date/:startDate"""
		payload = self._http.get(
			f"/v1/api/accounts/{account_id}/orders/start-date/{start_date}"
		)
		if not isinstance(payload, list):
			return []
		return [HistoricalOrder.from_api(item) for item in payload if isinstance(item, dict)]

	def get_historical_orders_paginated(
		self,
		account_id: str,
		start_date: str,
		*,
		symbol: str | None = None,
		number_of_days: int | None = None,
		offset: int | None = None,
		limit: int | None = None,
	) -> TradingHistoryPage:
		"""GET /v1/api/accounts/:accountId/orders-with-pagination/start-date/:startDate"""
		params: dict[str, Any] = {}
		if symbol is not None:
			params["symbol"] = symbol
		if number_of_days is not None:
			params["numberOfDays"] = number_of_days
		if offset is not None:
			params["offset"] = offset
		if limit is not None:
			params["limit"] = limit

		payload = self._http.get(
			f"/v1/api/accounts/{account_id}/orders-with-pagination/start-date/{start_date}",
			params=params or None,
		)
		if not isinstance(payload, dict):
			payload = {}
		return TradingHistoryPage.from_api(payload)

	def get_order(self, account_id: str, order_id: str) -> Order:
		"""GET /v1/api/accounts/:accountId/order/:orderId"""
		payload = self._http.get(f"/v1/api/accounts/{account_id}/order/{order_id}")
		if not isinstance(payload, dict):
			payload = {}
		return Order.from_api(payload)

	def create_order(self, account_id: str, order: OrderRequest) -> Order:
		"""POST /v1/api/accounts/:accountId/order"""
		payload = self._http.post(
			f"/v1/api/accounts/{account_id}/order",
			json_body=order.to_api(),
		)
		if not isinstance(payload, dict):
			payload = {}
		return Order.from_api(payload)

	def cancel_order(self, account_id: str, client_order_id: str) -> Order:
		"""DELETE /v1/api/accounts/:accountId/orders/:clientOrderId"""
		payload = self._http.delete(
			f"/v1/api/accounts/{account_id}/orders/{client_order_id}"
		)
		if not isinstance(payload, dict):
			payload = {}
		return Order.from_api(payload)

	def cancel_all_orders(self, account_id: str, *, symbol: str | None = None) -> CancelAllOrdersResponse:
		"""DELETE /v1/api/accounts/orders"""
		params = {"symbol": symbol} if symbol else None
		payload = self._http.delete(
			"/v1/api/accounts/orders",
			params=params,
			form_body={"account": account_id},
		)
		if not isinstance(payload, dict):
			payload = {}
		return CancelAllOrdersResponse.from_api(payload)

	def get_routes(self, account_id: str) -> RoutesResponse:
		"""GET /v1/api/accounts/:accountId/routes"""
		payload = self._http.get(f"/v1/api/accounts/{account_id}/routes")
		if not isinstance(payload, dict):
			payload = {}
		return RoutesResponse.from_api(payload)

	def is_easy_to_borrow(self, account_id: str, symbol: str) -> EasyToBorrowResponse:
		"""GET /v1/api/accounts/:accountId/is-easy-to-borrow/symbol/:symbol"""
		payload = self._http.get(
			f"/v1/api/accounts/{account_id}/is-easy-to-borrow/symbol/{symbol}"
		)
		if not isinstance(payload, dict):
			payload = {}
		return EasyToBorrowResponse.from_api(payload)