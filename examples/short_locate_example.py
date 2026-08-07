from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict
from pathlib import Path

from dotenv import load_dotenv

# Allow running this file directly via: python examples/short_locate_example.py
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from tradezero import ShortLocateWorkflow, TradeZeroClient, TimeInForce


def _pretty_print(title: str, payload: object) -> None:
    print(f"\n=== {title} ===")
    print(json.dumps(payload, indent=2, sort_keys=True))


def main() -> int:
    """
    Example usage of the short-locate workflow extension.

    Required environment variables:
    - TZ_API_KEY_ID
    - TZ_API_SECRET_KEY (or TZ_API_SECRET)

    Optional:
    - TZ_ACCOUNT (if omitted, the first account returned by list_accounts is used)
    - TZ_SYMBOL  (defaults to TSLA)
    - TZ_QUANTITY (defaults to 100)
    """
    load_dotenv(PROJECT_ROOT / ".env")
    client = TradeZeroClient.from_env()

    account_id = os.getenv("TZ_ACCOUNT", "").strip()
    if not account_id:
        accounts = client.accounts.list_accounts()
        if accounts:
            account_id = accounts[0].account
            print(f"Using account: {account_id}")

    if not account_id:
        print("No account id available. Set TZ_ACCOUNT or ensure list_accounts returns data.")
        return 1

    symbol = os.getenv("TZ_SYMBOL", "TSLA").strip()
    quantity = int(os.getenv("TZ_QUANTITY", "100"))

    print(f"Attempting short-locate for {quantity} shares of {symbol}")

    workflow = ShortLocateWorkflow(client)

    def on_status(message: str) -> None:
        print(f"[status] {message}")

    try:
        # Run the locate workflow and then initiate the short-sell order.
        # Use workflow.execute(...) if you only want to obtain the locate.
        result = workflow.execute_and_short(
            account_id=account_id,
            symbol=symbol,
            quantity=quantity,
            order_type=os.getenv("TZ_ORDER_TYPE", "Market").strip(),
            time_in_force=os.getenv("TZ_TIME_IN_FORCE", TimeInForce.DAY).strip(),
            limit_price=float(limit_price) if (limit_price := os.getenv("TZ_LIMIT_PRICE")) else None,
            poll_interval=2.0,
            on_status=on_status,
        )

        _pretty_print("Short Locate Result", asdict(result))

        if result.easy_to_borrow:
            print(f"\n{symbol} is easy-to-borrow. Short order submitted without a locate.")
        elif result.inventory_record is not None:
            available = result.inventory_record.available_quantity
            print(f"\nLocate ready: {available} shares available to short.")

        if result.order is not None:
            print(f"Order submitted: {result.order.order_id} ({result.order.order_status})")

        return 0
    except Exception as exc:
        print(f"Short-locate workflow failed: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
