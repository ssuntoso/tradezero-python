# TradeZero Python SDK

This repository contains a Python client for the TradeZero Trading API.

## What it provides

- A `TradeZeroClient` entry point for interacting with the API.
- Category-based services exposed via `TradeZeroClient`:
	- `client.accounts`: list accounts, account details, account pnl
	- `client.cash`: cash transaction history (paginated)
	- `client.positions`: open and closed positions
	- `client.orders`: create/read/cancel orders, routes, easy-to-borrow, historical paging
	- `client.locates`: quote/accept/cancel/sell locates, inventory, history
- Lightweight models split by category under `tradezero/models/`.
- Extension helpers under `tradezero.ext/`:
	- `ShortLocateWorkflow` / `short_sell_locate`: automates the async ETB check → quote → poll → accept → inventory workflow for short selling.

## Installation

Install the runtime dependency from the repository root:

```bash
python -m pip install -r requirements.txt
```

If you are running directly from the checkout, the package can be imported from the repository root without any additional packaging step.

## Configuration

Set the required environment variables before running the example:

```bash
export TZ_API_KEY_ID="your-api-key-id"
export TZ_API_SECRET_KEY="your-api-secret-key"
```

Optional values:

```bash
export TZ_ACCOUNT="your-account-id"
export TZ_BASE_URL="https://api.tradezero.com"
export TZ_TIMEOUT="30"
```

## Example usage

Run the bundled example:

```bash
python examples/account_services_example.py
```

## Testing

Run the unit tests with:

```bash
python -m unittest discover -s test -p "test_*.py"
```
