from __future__ import annotations

import unittest
from dataclasses import dataclass

from tradezero.ext.short_locate import (
    OFFERED_STATUS,
    ShortLocateError,
    ShortLocateWorkflow,
    short_sell_locate,
    short_sell_locate_and_short,
)
from tradezero.models.locates import (
    LocateAcceptRequest,
    LocateActionResponse,
    LocateHistoryResponse,
    LocateInventoryResponse,
    LocateQuoteRequest,
    LocateRecord,
    LocateSellRequest,
)
from tradezero.models.orders import EasyToBorrowResponse, Order, OrderRequest


class _FakeLocateService:
    def __init__(self) -> None:
        self.history_calls: list[str] = []
        self.inventory_calls: list[str] = []
        self.quote_calls: list[LocateQuoteRequest] = []
        self.accept_calls: list[LocateAcceptRequest] = []
        self.sell_calls: list[LocateSellRequest] = []
        self.history_responses: list[LocateHistoryResponse] = []
        self.inventory_responses: list[LocateInventoryResponse] = []
        self.history_index: int = 0
        self.inventory_index: int = 0

    def locate_quote(self, request: LocateQuoteRequest) -> LocateActionResponse:
        self.quote_calls.append(request)
        return LocateActionResponse(message="true", raw={"locateQuoteSent": "true"})

    def accept_locate_quote(self, request: LocateAcceptRequest) -> LocateActionResponse:
        self.accept_calls.append(request)
        return LocateActionResponse(message="true", raw={"locateAcceptSent": "true"})

    def sell_locate_for_credit(self, request: LocateSellRequest) -> LocateActionResponse:
        self.sell_calls.append(request)
        return LocateActionResponse(message="true", raw={"locateSellbackSent": "true"})

    def get_locates_history(self, account_id: str) -> LocateHistoryResponse:
        self.history_calls.append(account_id)
        response = self.history_responses[self.history_index]
        if self.history_index + 1 < len(self.history_responses):
            self.history_index += 1
        return response

    def get_locates_inventory(self, account_id: str) -> LocateInventoryResponse:
        self.inventory_calls.append(account_id)
        response = self.inventory_responses[self.inventory_index]
        if self.inventory_index + 1 < len(self.inventory_responses):
            self.inventory_index += 1
        return response


class _FakeOrdersService:
    def __init__(self, easy_to_borrow: bool = False):
        self.easy_to_borrow = easy_to_borrow
        self.etb_calls: list[tuple[str, str]] = []
        self.create_calls: list[tuple[str, OrderRequest]] = []
        self.order_to_return: Order = Order(
            order_id="o1",
            client_order_id="c1",
            order_status="Submitted",
            symbol="TSLA",
            traded_symbol="TSLA",
            side="Sell",
            open_close="Open",
            order_type="Market",
            security_type="Stock",
            time_in_force="Day",
            route="",
            order_quantity=100,
            filled_quantity=0,
            remaining_quantity=100,
            limit_price=0.0,
            stop_price=0.0,
            average_fill_price=0.0,
            text="",
            start_time="",
            last_updated="",
            raw={},
        )

    def is_easy_to_borrow(self, account_id: str, symbol: str) -> EasyToBorrowResponse:
        self.etb_calls.append((account_id, symbol))
        return EasyToBorrowResponse(is_easy_to_borrow=self.easy_to_borrow)

    def create_order(self, account_id: str, order: OrderRequest) -> Order:
        self.create_calls.append((account_id, order))
        return self.order_to_return


@dataclass
class _FakeClient:
    orders: _FakeOrdersService
    locates: _FakeLocateService


class ShortLocateWorkflowTests(unittest.TestCase):
    def _record(
        self,
        *,
        quote_req_id: str = "q1",
        locate_status: int = OFFERED_STATUS,
        locate_type: str = "Locate",
        rate: float = 0.05,
    ) -> LocateRecord:
        return LocateRecord(
            quote_req_id=quote_req_id,
            symbol="TSLA",
            locate_type=locate_type,
            locate_status=locate_status,
            quantity=100,
            available_quantity=100,
            rate=rate,
            text="",
            raw={},
        )

    def test_easy_to_borrow_returns_immediately(self) -> None:
        client = _FakeClient(
            orders=_FakeOrdersService(easy_to_borrow=True),
            locates=_FakeLocateService(),
        )
        workflow = ShortLocateWorkflow(client)  # type: ignore[arg-type]

        result = workflow.execute("ACC", "AAPL", 100)

        self.assertTrue(result.easy_to_borrow)
        self.assertIsNone(result.accepted_record)
        self.assertEqual(client.orders.etb_calls, [("ACC", "AAPL")])
        self.assertEqual(client.locates.quote_calls, [])

    def test_full_workflow_with_single_offer(self) -> None:
        locates = _FakeLocateService()
        locates.history_responses = [
            LocateHistoryResponse(locate_history=[]),
            LocateHistoryResponse(locate_history=[self._record(quote_req_id="q1")]),
        ]
        locates.inventory_responses = [
            LocateInventoryResponse(locate_inventory=[]),
            LocateInventoryResponse(locate_inventory=[self._record(quote_req_id="q1")]),
        ]
        client = _FakeClient(
            orders=_FakeOrdersService(easy_to_borrow=False),
            locates=locates,
        )
        workflow = ShortLocateWorkflow(client)  # type: ignore[arg-type]

        result = workflow.execute("ACC", "TSLA", 100, quote_req_id="q1", poll_interval=0.0)

        self.assertFalse(result.easy_to_borrow)
        self.assertIsNotNone(result.accepted_record)
        self.assertEqual(result.accepted_record.quote_req_id, "q1")  # type: ignore[union-attr]
        self.assertIsNotNone(result.inventory_record)
        self.assertEqual(client.locates.accept_calls[0].quote_req_id, "q1")

    def test_reg_sho_prefers_single_use_when_requested(self) -> None:
        locates = _FakeLocateService()
        pre_borrow = self._record(quote_req_id="q1", locate_type="PreBorrow", rate=0.05)
        single_use = self._record(quote_req_id="q1.SU", locate_type="SingleUse", rate=0.03)
        locates.history_responses = [
            LocateHistoryResponse(locate_history=[pre_borrow, single_use]),
        ]
        locates.inventory_responses = [
            LocateInventoryResponse(locate_inventory=[single_use]),
        ]
        client = _FakeClient(
            orders=_FakeOrdersService(easy_to_borrow=False),
            locates=locates,
        )
        workflow = ShortLocateWorkflow(client)  # type: ignore[arg-type]

        result = workflow.execute("ACC", "TSLA", 100, quote_req_id="q1", poll_interval=0.0)

        self.assertEqual(result.accepted_record, single_use)
        self.assertEqual(result.alternative_record, pre_borrow)
        self.assertEqual(result.accepted_locate_type, "SingleUse")
        self.assertEqual(client.locates.accept_calls[0].quote_req_id, "q1.SU")

    def test_reg_sho_falls_back_to_pre_borrow_when_single_use_disabled(self) -> None:
        locates = _FakeLocateService()
        pre_borrow = self._record(quote_req_id="q1", locate_type="PreBorrow", rate=0.05)
        single_use = self._record(quote_req_id="q1.SU", locate_type="SingleUse", rate=0.03)
        locates.history_responses = [
            LocateHistoryResponse(locate_history=[pre_borrow, single_use]),
        ]
        locates.inventory_responses = [
            LocateInventoryResponse(locate_inventory=[pre_borrow]),
        ]
        client = _FakeClient(
            orders=_FakeOrdersService(easy_to_borrow=False),
            locates=locates,
        )
        workflow = ShortLocateWorkflow(client)  # type: ignore[arg-type]

        result = workflow.execute(
            "ACC", "TSLA", 100, quote_req_id="q1", poll_interval=0.0, prefer_single_use=False
        )

        self.assertEqual(result.accepted_record, pre_borrow)
        self.assertEqual(result.alternative_record, single_use)
        self.assertEqual(client.locates.accept_calls[0].quote_req_id, "q1")

    def test_timeout_when_no_offer_arrives(self) -> None:
        locates = _FakeLocateService()
        locates.history_responses = [LocateHistoryResponse(locate_history=[])]
        client = _FakeClient(
            orders=_FakeOrdersService(easy_to_borrow=False),
            locates=locates,
        )
        workflow = ShortLocateWorkflow(client)  # type: ignore[arg-type]

        with self.assertRaises(ShortLocateError):
            workflow.execute("ACC", "TSLA", 100, quote_req_id="q1", poll_interval=0.0, max_wait=0.0)

    def test_timeout_when_inventory_never_updates(self) -> None:
        locates = _FakeLocateService()
        locates.history_responses = [
            LocateHistoryResponse(locate_history=[self._record(quote_req_id="q1")]),
        ]
        locates.inventory_responses = [
            LocateInventoryResponse(locate_inventory=[]),
        ]
        client = _FakeClient(
            orders=_FakeOrdersService(easy_to_borrow=False),
            locates=locates,
        )
        workflow = ShortLocateWorkflow(client)  # type: ignore[arg-type]

        with self.assertRaises(ShortLocateError):
            workflow.execute(
                "ACC", "TSLA", 100, quote_req_id="q1", poll_interval=0.0, inventory_timeout=0.0
            )

    def test_sell_unused_calls_service(self) -> None:
        locates = _FakeLocateService()
        client = _FakeClient(
            orders=_FakeOrdersService(easy_to_borrow=False),
            locates=locates,
        )
        workflow = ShortLocateWorkflow(client)  # type: ignore[arg-type]

        workflow.sell_unused("ACC", "q1", "TSLA", "PreBorrow", 50)

        self.assertEqual(len(client.locates.sell_calls), 1)
        self.assertEqual(client.locates.sell_calls[0].quantity, 50)

    def test_short_sell_locate_function_runs_workflow(self) -> None:
        locates = _FakeLocateService()
        locates.history_responses = [
            LocateHistoryResponse(locate_history=[self._record(quote_req_id="q1")]),
        ]
        locates.inventory_responses = [
            LocateInventoryResponse(locate_inventory=[self._record(quote_req_id="q1")]),
        ]
        client = _FakeClient(
            orders=_FakeOrdersService(easy_to_borrow=False),
            locates=locates,
        )

        result = short_sell_locate(client, "ACC", "TSLA", 100, quote_req_id="q1", poll_interval=0.0)  # type: ignore[arg-type]

        self.assertEqual(result.quote_req_id, "q1")
        self.assertFalse(result.easy_to_borrow)

    def test_place_short_sell_order(self) -> None:
        orders = _FakeOrdersService(easy_to_borrow=False)
        client = _FakeClient(
            orders=orders,
            locates=_FakeLocateService(),
        )
        workflow = ShortLocateWorkflow(client)  # type: ignore[arg-type]

        order = workflow.place_short_sell_order(
            "ACC", "TSLA", 100, order_type="Limit", limit_price=200.0
        )

        self.assertEqual(order.order_id, "o1")
        self.assertEqual(len(orders.create_calls), 1)
        account_id, request = orders.create_calls[0]
        self.assertEqual(account_id, "ACC")
        self.assertEqual(request.symbol, "TSLA")
        self.assertEqual(request.order_quantity, 100)
        self.assertEqual(request.side, "Sell")
        self.assertEqual(request.open_close, "Open")
        self.assertEqual(request.order_type, "Limit")
        self.assertEqual(request.limit_price, 200.0)

    def test_execute_and_short_places_order_after_locate(self) -> None:
        locates = _FakeLocateService()
        locates.history_responses = [
            LocateHistoryResponse(locate_history=[self._record(quote_req_id="q1")]),
        ]
        locates.inventory_responses = [
            LocateInventoryResponse(locate_inventory=[self._record(quote_req_id="q1")]),
        ]
        orders = _FakeOrdersService(easy_to_borrow=False)
        client = _FakeClient(orders=orders, locates=locates)
        workflow = ShortLocateWorkflow(client)  # type: ignore[arg-type]

        result = workflow.execute_and_short(
            "ACC", "TSLA", 100, quote_req_id="q1", poll_interval=0.0, order_type="Market"
        )

        self.assertFalse(result.easy_to_borrow)
        self.assertEqual(result.accepted_record.quote_req_id, "q1")  # type: ignore[union-attr]
        self.assertIsNotNone(result.order)
        self.assertEqual(result.order.order_id, "o1")  # type: ignore[union-attr]
        self.assertEqual(orders.create_calls[0][1].side, "Sell")

    def test_execute_and_short_for_easy_to_borrow(self) -> None:
        orders = _FakeOrdersService(easy_to_borrow=True)
        client = _FakeClient(
            orders=orders,
            locates=_FakeLocateService(),
        )
        workflow = ShortLocateWorkflow(client)  # type: ignore[arg-type]

        result = workflow.execute_and_short(
            "ACC", "AAPL", 50, poll_interval=0.0, order_type="Limit", limit_price=150.0
        )

        self.assertTrue(result.easy_to_borrow)
        self.assertIsNotNone(result.order)
        self.assertEqual(result.order.order_id, "o1")  # type: ignore[union-attr]
        self.assertEqual(orders.create_calls[0][1].symbol, "AAPL")
        self.assertEqual(orders.create_calls[0][1].limit_price, 150.0)
        self.assertEqual(client.locates.quote_calls, [])

    def test_short_sell_locate_and_short_function(self) -> None:
        locates = _FakeLocateService()
        locates.history_responses = [
            LocateHistoryResponse(locate_history=[self._record(quote_req_id="q1")]),
        ]
        locates.inventory_responses = [
            LocateInventoryResponse(locate_inventory=[self._record(quote_req_id="q1")]),
        ]
        client = _FakeClient(
            orders=_FakeOrdersService(easy_to_borrow=False),
            locates=locates,
        )

        result = short_sell_locate_and_short(
            client, "ACC", "TSLA", 100, quote_req_id="q1", poll_interval=0.0  # type: ignore[arg-type]
        )

        self.assertEqual(result.quote_req_id, "q1")
        self.assertFalse(result.easy_to_borrow)
        self.assertIsNotNone(result.order)


if __name__ == "__main__":
    unittest.main()
