from __future__ import annotations


class OrderSide:
	"""Order side values."""

	BUY = "Buy"
	SELL = "Sell"


class OrderType:
	"""Order type values."""

	MARKET = "Market"
	LIMIT = "Limit"
	STOP = "Stop"
	STOP_LIMIT = "StopLimit"


class TimeInForce:
	"""Time-in-force values."""

	DAY = "Day"
	GTC = "GTC"
	IOC = "IOC"
	FOK = "FOK"


class SecurityType:
	"""Security type values."""

	STOCK = "Stock"
	OPTION = "Option"


class OpenClose:
	"""Open/close values."""

	OPEN = "Open"
	CLOSE = "Close"
