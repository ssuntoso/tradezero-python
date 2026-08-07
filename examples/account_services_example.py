from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from dataclasses import asdict
from dotenv import load_dotenv

# Allow running this file directly via: python examples/account_services_example.py
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from tradezero import APIError, NetworkError, TradeZeroClient, TradeZeroError


def _pretty_print(title: str, payload: object) -> None:
    print(f"\n=== {title} ===")
    print(json.dumps(payload, indent=2, sort_keys=True))


def main() -> int:
    """
    Example usage for AccountsService.

    Required environment variables:
    - TZ_API_KEY_ID
    - TZ_API_SECRET_KEY (or TZ_API_SECRET)

    Optional:
    - TZ_ACCOUNT (if omitted, first account returned by list_accounts is used)
    - TZ_BASE_URL
    - TZ_TIMEOUT
    """
    try:
        load_dotenv(PROJECT_ROOT / ".env")
        client = TradeZeroClient.from_env()

        accounts = client.accounts.list_accounts()
        _pretty_print("List Accounts", [asdict(account) for account in accounts])

        account_id = os.getenv("TZ_ACCOUNT", "").strip()
        if not account_id and accounts:
            account_id = accounts[0].account

        if not account_id:
            print("No account id available. Set TZ_ACCOUNT or ensure list_accounts returns data.")
            return 0

        account_details = client.accounts.get_account(account_id)
        _pretty_print("Account Details", asdict(account_details))

        account_pnl = client.accounts.get_account_pnl(account_id)
        _pretty_print("Account PnL", asdict(account_pnl))

        return 0
    except APIError as exc:
        print(f"API error: status={exc.status_code}, message={exc}")
        if exc.response_data:
            _pretty_print("API Error Payload", exc.response_data)
        return 1
    except NetworkError as exc:
        print(f"Network error: {exc}")
        return 1
    except TradeZeroError as exc:
        print(f"TradeZero SDK error: {exc}")
        return 1
    except Exception as exc:
        print(f"Unexpected error: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
