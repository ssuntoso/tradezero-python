from __future__ import annotations

import unittest

from tradezero.client import TradeZeroClient
from tradezero.config import TradeZeroConfig
from tradezero.models.locates import (
    LocateAcceptRequest,
    LocateQuoteRequest,
    LocateSellRequest,
)
from tradezero.models.orders import OrderRequest
from tradezero.services.accounts import AccountsService
from tradezero.services.cash import CashService
from tradezero.services.locate import LocateService
from tradezero.services.orders import OrdersService
from tradezero.services.positions import PositionsService


class _StubHTTPClient:
    def __init__(self, responses: dict[object, object]):
        self._responses = responses
        self.calls: list[dict[str, object]] = []

    def _response(self, method: str, path: str) -> object:
        if (method, path) in self._responses:
            return self._responses[(method, path)]
        return self._responses[path]

    def get(self, path: str, *, params: dict[str, object] | None = None) -> object:
        self.calls.append({"method": "GET", "path": path, "params": params})
        return self._response("GET", path)

    def post(
        self,
        path: str,
        *,
        params: dict[str, object] | None = None,
        json_body: dict[str, object] | None = None,
        form_body: dict[str, object] | None = None,
    ) -> object:
        self.calls.append(
            {
                "method": "POST",
                "path": path,
                "params": params,
                "json_body": json_body,
                "form_body": form_body,
            }
        )
        return self._response("POST", path)

    def delete(
        self,
        path: str,
        *,
        params: dict[str, object] | None = None,
        json_body: dict[str, object] | None = None,
        form_body: dict[str, object] | None = None,
    ) -> object:
        self.calls.append(
            {
                "method": "DELETE",
                "path": path,
                "params": params,
                "json_body": json_body,
                "form_body": form_body,
            }
        )
        return self._response("DELETE", path)


class AccountsServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.account_payload = {
            "account": "TZP123456",
            "accountStatus": "Active",
            "availableCash": 1000.5,
            "buyingPower": 4000,
            "equity": 2500,
            "leverage": 4,
            "optContractsTraded": 2,
            "optLevel": 1,
            "optionCashTotalBalance": 150,
            "optionTradingLevel": 1,
            "overnightBp": 2000,
            "realized": 12.5,
            "sharesTraded": 44,
            "sodEquity": 2400,
            "totalCommissions": 3.5,
            "totalLocateCosts": 1.25,
            "usedLeverage": 1.1,
        }
        self.pnl_payload = {
            "accountValue": 2700,
            "allowedLeverage": 4,
            "availableCash": 990,
            "dayPnl": 25,
            "dayRealized": 10,
            "dayUnrealized": 15,
            "equityRatio": 0.37,
            "exposure": 1250,
            "optionCashUsed": 50,
            "pnl": [{"symbol": "AAPL", "unrealized": 15}],
            "sharesTraded": 20,
            "totalUnrealized": 120,
            "usedLeverage": 1.2,
        }

    def test_list_accounts_maps_payload_to_models(self) -> None:
        stub_http = _StubHTTPClient({"/v1/api/accounts": [self.account_payload]})
        service = AccountsService(stub_http)  # type: ignore[arg-type]

        accounts = service.list_accounts()

        self.assertEqual(stub_http.calls[0]["path"], "/v1/api/accounts")
        self.assertEqual(len(accounts), 1)
        self.assertEqual(accounts[0].account, "TZP123456")
        self.assertEqual(accounts[0].account_status, "Active")

    def test_get_account_and_pnl_routes(self) -> None:
        stub_http = _StubHTTPClient(
            {
                "/v1/api/account/TZP123456": self.account_payload,
                "/v1/api/accounts/TZP123456/pnl": self.pnl_payload,
            }
        )
        service = AccountsService(stub_http)  # type: ignore[arg-type]

        account = service.get_account("TZP123456")
        pnl = service.get_account_pnl("TZP123456")

        self.assertEqual(account.account, "TZP123456")
        self.assertEqual(pnl.day_pnl, 25.0)


class CashServiceTests(unittest.TestCase):
    def test_get_cash_transactions_maps_envelope_and_query_params(self) -> None:
        stub_http = _StubHTTPClient(
            {
                "/v1/api/accounts/TZP123456/cash-transactions/start-date/2026-08-01": {
                    "cashHistory": [{"id": "ct1"}],
                    "pagination": {"offset": 5, "limit": 100},
                }
            }
        )
        service = CashService(stub_http)  # type: ignore[arg-type]

        page = service.get_cash_transactions(
            "TZP123456",
            "2026-08-01",
            number_of_days=10,
            offset=5,
            limit=100,
        )

        self.assertEqual(
            stub_http.calls[0]["path"],
            "/v1/api/accounts/TZP123456/cash-transactions/start-date/2026-08-01",
        )
        self.assertEqual(
            stub_http.calls[0]["params"],
            {"numberOfDays": 10, "offset": 5, "limit": 100},
        )
        self.assertEqual(page.cash_history[0].transaction_id, "ct1")


class PositionsServiceTests(unittest.TestCase):
    def test_positions_endpoints(self) -> None:
        stub_http = _StubHTTPClient(
            {
                "/v1/api/accounts/TZP123456/positions": {"positions": [{"symbol": "AAPL"}]},
                "/v1/api/accounts/TZP123456/positions/closed": {
                    "closedPositions": [{"symbol": "MSFT"}]
                },
            }
        )
        service = PositionsService(stub_http)  # type: ignore[arg-type]

        positions = service.get_positions("TZP123456")
        closed = service.get_closed_positions("TZP123456")

        self.assertEqual(positions.positions[0].symbol, "AAPL")
        self.assertEqual(closed.closed_positions[0].symbol, "MSFT")


class OrdersServiceTests(unittest.TestCase):
    def test_order_read_endpoints(self) -> None:
        stub_http = _StubHTTPClient(
            {
                "/v1/api/accounts/TZP123456/orders": [{"orderId": "o1"}],
                "/v1/api/accounts/TZP123456/orders/start-date/2026-08-01": [
                    {"orderId": "o2"}
                ],
                "/v1/api/accounts/TZP123456/orders-with-pagination/start-date/2026-08-01": {
                    "tradingHistory": [{"orderId": "o3"}],
                    "pagination": {"offset": 0, "limit": 25},
                },
                "/v1/api/accounts/TZP123456/order/abc123": {"orderId": "abc123"},
                "/v1/api/accounts/TZP123456/routes": {"routes": [{"name": "SMART"}]},
                "/v1/api/accounts/TZP123456/is-easy-to-borrow/symbol/TSLA": {
                    "isEasyToBorrow": True
                },
            }
        )
        service = OrdersService(stub_http)  # type: ignore[arg-type]

        todays = service.get_todays_orders("TZP123456")
        historical = service.get_historical_orders("TZP123456", "2026-08-01")
        paged = service.get_historical_orders_paginated(
            "TZP123456",
            "2026-08-01",
            symbol="AAPL",
            number_of_days=30,
            offset=0,
            limit=25,
        )
        one_order = service.get_order("TZP123456", "abc123")
        routes = service.get_routes("TZP123456")
        etb = service.is_easy_to_borrow("TZP123456", "TSLA")

        self.assertEqual(todays[0].order_id, "o1")
        self.assertEqual(historical[0].order_id, "o2")
        self.assertEqual(paged.trading_history[0].order_id, "o3")
        self.assertEqual(one_order.order_id, "abc123")
        self.assertEqual(routes.routes[0].name, "SMART")
        self.assertTrue(etb.is_easy_to_borrow)

    def test_order_write_endpoints(self) -> None:
        stub_http = _StubHTTPClient(
            {
                ("POST", "/v1/api/accounts/TZP123456/order"): {"orderId": "n1"},
                ("DELETE", "/v1/api/accounts/TZP123456/orders/coid1"): {"orderId": "coid1"},
                ("DELETE", "/v1/api/accounts/orders"): {
                    "message": "Cancel Request Submitted Successfully"
                },
            }
        )
        service = OrdersService(stub_http)  # type: ignore[arg-type]

        created = service.create_order(
            "TZP123456",
            OrderRequest(
                order_quantity=10,
                order_type="Limit",
                security_type="Stock",
                symbol="AAPL",
                time_in_force="Day",
                side="Buy",
                open_close="Open",
                limit_price=150.25,
            ),
        )
        canceled = service.cancel_order("TZP123456", "coid1")
        cancel_all = service.cancel_all_orders("TZP123456", symbol="AAPL")

        self.assertEqual(created.order_id, "n1")
        self.assertEqual(canceled.order_id, "coid1")
        self.assertIn("Successfully", cancel_all.message)
        self.assertEqual(stub_http.calls[0]["json_body"]["openClose"], "Open")
        self.assertEqual(stub_http.calls[2]["form_body"], {"account": "TZP123456"})


class LocateServiceTests(unittest.TestCase):
    def test_locate_endpoints(self) -> None:
        stub_http = _StubHTTPClient(
            {
                ("POST", "/v1/api/accounts/locates/quote"): {
                    "locateQuoteSent": "submitted"
                },
                ("POST", "/v1/api/accounts/locates/accept"): {
                    "locateAcceptSent": "submitted"
                },
                ("DELETE", "/v1/api/accounts/locates/cancel/accounts/TZP123456/quoteReqID/q1"): {
                    "message": "canceled"
                },
                ("POST", "/v1/api/accounts/locates/sell"): {
                    "locateSellbackSent": "submitted"
                },
                "/v1/api/accounts/TZP123456/locates/inventory": {
                    "locateInventory": [{"symbol": "TSLA"}]
                },
                "/v1/api/accounts/TZP123456/locates/history": {
                    "locateHistory": [{"symbol": "TSLA", "locateStatus": 65}]
                },
            }
        )
        service = LocateService(stub_http)  # type: ignore[arg-type]

        quote = service.locate_quote(
            LocateQuoteRequest(account="TZP123456", quantity=100, quote_req_id="q1", symbol="TSLA")
        )
        accept = service.accept_locate_quote(
            LocateAcceptRequest(account_id="TZP123456", quote_req_id="q1")
        )
        cancel = service.cancel_locate_quote("TZP123456", "q1")
        sell = service.sell_locate_for_credit(
            LocateSellRequest(
                account="TZP123456",
                locate_type="PreBorrow",
                quantity=100,
                quote_req_id="q1",
                symbol="TSLA",
            )
        )
        inventory = service.get_locates_inventory("TZP123456")
        history = service.get_locates_history("TZP123456")

        self.assertEqual(quote.message, "submitted")
        self.assertEqual(accept.message, "submitted")
        self.assertEqual(cancel.message, "canceled")
        self.assertEqual(sell.message, "submitted")
        self.assertEqual(inventory.locate_inventory[0].symbol, "TSLA")
        self.assertEqual(history.locate_history[0].locate_status, 65)


class TradeZeroClientServicesTests(unittest.TestCase):
    def test_client_exposes_services(self) -> None:
        config = TradeZeroConfig(api_key_id="key", api_secret_key="secret")

        client = TradeZeroClient(config)

        self.assertIsInstance(client.accounts, AccountsService)
        self.assertIsInstance(client.cash, CashService)
        self.assertIsInstance(client.positions, PositionsService)
        self.assertIsInstance(client.orders, OrdersService)
        self.assertIsInstance(client.locates, LocateService)


if __name__ == "__main__":
    unittest.main()
