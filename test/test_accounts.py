from __future__ import annotations

import unittest

from tradezero.client import TradeZeroClient
from tradezero.config import TradeZeroConfig
from tradezero.services.accounts import AccountsService


class _StubHTTPClient:
    def __init__(self, responses: dict[str, object]):
        self._responses = responses
        self.called_paths: list[str] = []

    def get(self, path: str, *, params: dict[str, object] | None = None) -> object:
        self.called_paths.append(path)
        return self._responses[path]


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

        self.assertEqual(stub_http.called_paths, ["/v1/api/accounts"])
        self.assertEqual(len(accounts), 1)
        self.assertEqual(accounts[0].account, "TZP123456")
        self.assertEqual(accounts[0].account_status, "Active")
        self.assertEqual(accounts[0].available_cash, 1000.5)

    def test_list_accounts_maps_wrapped_accounts_payload(self) -> None:
        stub_http = _StubHTTPClient({
            "/v1/api/accounts": {"accounts": [self.account_payload]}
        })
        service = AccountsService(stub_http)  # type: ignore[arg-type]

        accounts = service.list_accounts()

        self.assertEqual(stub_http.called_paths, ["/v1/api/accounts"])
        self.assertEqual(len(accounts), 1)
        self.assertEqual(accounts[0].account, "TZP123456")

    def test_get_account_uses_documented_route(self) -> None:
        stub_http = _StubHTTPClient({"/v1/api/account/TZP123456": self.account_payload})
        service = AccountsService(stub_http)  # type: ignore[arg-type]

        account = service.get_account("TZP123456")

        self.assertEqual(stub_http.called_paths, ["/v1/api/account/TZP123456"])
        self.assertEqual(account.account, "TZP123456")
        self.assertEqual(account.shares_traded, 44)

    def test_get_account_pnl_uses_documented_route(self) -> None:
        stub_http = _StubHTTPClient({"/v1/api/accounts/TZP123456/pnl": self.pnl_payload})
        service = AccountsService(stub_http)  # type: ignore[arg-type]

        pnl = service.get_account_pnl("TZP123456")

        self.assertEqual(stub_http.called_paths, ["/v1/api/accounts/TZP123456/pnl"])
        self.assertEqual(pnl.day_pnl, 25.0)
        self.assertEqual(pnl.total_unrealized, 120.0)
        self.assertEqual(len(pnl.pnl), 1)

    def test_handles_unexpected_payload_types(self) -> None:
        stub_http = _StubHTTPClient(
            {
                "/v1/api/accounts": {"unexpected": "dict"},
                "/v1/api/account/TZP0": "not-a-dict",
                "/v1/api/accounts/TZP0/pnl": "not-a-dict",
            }
        )
        service = AccountsService(stub_http)  # type: ignore[arg-type]

        accounts = service.list_accounts()
        account = service.get_account("TZP0")
        pnl = service.get_account_pnl("TZP0")

        self.assertEqual(accounts, [])
        self.assertEqual(account.account, "")
        self.assertEqual(pnl.account_value, 0.0)


class TradeZeroClientAccountsTests(unittest.TestCase):
    def test_client_exposes_accounts_service(self) -> None:
        config = TradeZeroConfig(api_key_id="key", api_secret_key="secret")

        client = TradeZeroClient(config)

        self.assertIsInstance(client.accounts, AccountsService)


if __name__ == "__main__":
    unittest.main()
