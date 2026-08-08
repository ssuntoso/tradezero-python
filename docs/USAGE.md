# Usage Guide

This guide covers the most common ways to use `tradezero-python`.

- [Initialization](#initialization)
- [Accounts](#accounts)
- [Orders](#orders)
- [Positions](#positions)
- [Cash transactions](#cash-transactions)
- [Locates](#locates)
- [Short-locate workflow](#short-locate-workflow)
- [Error handling](#error-handling)

## Initialization

The easiest way to create a client is from environment variables:

```python
from tradezero import TradeZeroClient

client = TradeZeroClient.from_env()
```

Required environment variables:

- `TZ_API_KEY_ID`
- `TZ_API_SECRET_KEY` (or `TZ_API_SECRET`)

Optional environment variables:

- `TZ_BASE_URL` — defaults to `https://webapi.tradezero.com`
- `TZ_TIMEOUT` — request timeout in seconds, defaults to `30`

You can also build a `TradeZeroConfig` explicitly:

```python
from tradezero import TradeZeroClient, TradeZeroConfig

config = TradeZeroConfig(
    api_key_id="your-key-id",
    api_secret_key="your-secret-key",
    base_url="https://webapi.tradezero.com",
    timeout=30.0,
)
client = TradeZeroClient(config)
```

## Accounts

```python
accounts = client.accounts.list_accounts()
for account in accounts:
    print(account.account, account.account_status)

account_id = accounts[0].account

details = client.accounts.get_account(account_id)
print(details.buying_power, details.equity)

pnl = client.accounts.get_account_pnl(account_id)
print(pnl)
```

## Orders

Create an order using `OrderRequest` and the enum helpers exported from the top-level package:

```python
from tradezero import OrderRequest, OrderSide, OrderType, SecurityType, TimeInForce

order = OrderRequest(
    symbol="AAPL",
    order_quantity=100,
    order_type=OrderType.MARKET,
    security_type=SecurityType.STOCK,
    time_in_force=TimeInForce.DAY,
    side=OrderSide.BUY,
)
created = client.orders.create_order(account_id, order)
print(created.order_id, created.order_status)
```

Other common order operations:

```python
# Today's orders
orders = client.orders.get_todays_orders(account_id)

# Historical orders
historical = client.orders.get_historical_orders(account_id, "2025-01-01")

# Paginated historical orders
page = client.orders.get_historical_orders_paginated(
    account_id,
    "2025-01-01",
    symbol="AAPL",
    limit=50,
)

# Get a single order
order = client.orders.get_order(account_id, created.order_id)

# Cancel by client order id
cancelled = client.orders.cancel_order(account_id, created.client_order_id)

# Cancel all orders (optionally filtered by symbol)
cancelled_all = client.orders.cancel_all_orders(account_id, symbol="AAPL")

# Available routes
routes = client.orders.get_routes(account_id)

# Easy-to-borrow check
etb = client.orders.is_easy_to_borrow(account_id, "TSLA")
print(etb.is_easy_to_borrow)
```

## Positions

```python
open_positions = client.positions.get_positions(account_id)
print(open_positions.positions)

closed = client.positions.get_closed_positions(account_id)
print(closed.closed_positions)
```

## Cash transactions

```python
page = client.cash.get_cash_transactions(
    account_id,
    "2025-01-01",
    number_of_days=30,
    limit=100,
)
print(page.cash_transactions)
```

## Locates

Request, accept, and manage hard-to-borrow locates directly:

```python
from tradezero import (
    LocateQuoteRequest,
    LocateAcceptRequest,
    LocateSellRequest,
)

quote = LocateQuoteRequest(
    account=account_id,
    symbol="TSLA",
    quantity=100,
)
ack = client.locates.locate_quote(quote)
print(ack.message)

# Poll history for the offered quote
history = client.locates.get_locates_history(account_id)

# Accept the quote
accept = LocateAcceptRequest(
    account_id=account_id,
    quote_req_id="quote-request-id",
)
client.locates.accept_locate_quote(accept)

# Wait for inventory to reflect the accepted locate
inventory = client.locates.get_locates_inventory(account_id)

# Sell unused locate shares back for credit
sell = LocateSellRequest(
    account=account_id,
    symbol="TSLA",
    locate_type="PB",
    quantity=100,
    quote_req_id="quote-request-id",
)
client.locates.sell_locate_for_credit(sell)
```

## Short-locate workflow

The `ShortLocateWorkflow` helper automates the full lifecycle for short selling:

1. Check if the symbol is easy-to-borrow.
2. If not, request a locate quote.
3. Poll locate history until an offer appears.
4. Accept the offered quote.
5. Poll inventory until the locate is available.
6. Optionally place the short-sell order.

```python
from tradezero import ShortLocateWorkflow, OrderType, TimeInForce

workflow = ShortLocateWorkflow(client)

def on_status(message: str) -> None:
    print("[status]", message)

result = workflow.execute_and_short(
    account_id=account_id,
    symbol="TSLA",
    quantity=100,
    order_type=OrderType.MARKET,
    time_in_force=TimeInForce.DAY,
    poll_interval=2.0,
    on_status=on_status,
)

if result.easy_to_borrow:
    print("Symbol is easy-to-borrow; short order submitted without locate.")
elif result.inventory_record is not None:
    print(f"Locate available: {result.inventory_record.available_quantity} shares")

if result.order is not None:
    print(f"Order: {result.order.order_id} ({result.order.order_status})")
```

Use `workflow.execute(...)` if you only need to obtain the locate without placing an order.

## Error handling

The SDK raises typed exceptions that all inherit from `TradeZeroError`:

```python
from tradezero import (
    TradeZeroClient,
    TradeZeroError,
    ConfigurationError,
    NetworkError,
    APIError,
    BadRequestError,
    AuthenticationError,
    NotFoundError,
    RateLimitError,
    ServerError,
)

try:
    client = TradeZeroClient.from_env()
    client.accounts.get_account(account_id)
except ConfigurationError as exc:
    print(f"Missing or invalid config: {exc}")
except AuthenticationError as exc:
    print(f"Authentication failed: {exc}")
except NetworkError as exc:
    print(f"Network error: {exc}")
except APIError as exc:
    print(f"API error {exc.status_code}: {exc}")
    print(exc.response_data)
except TradeZeroError as exc:
    print(f"SDK error: {exc}")
```
