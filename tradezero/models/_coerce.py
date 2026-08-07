from __future__ import annotations

from typing import Any


def to_float(value: Any, default: float = 0.0) -> float:
	try:
		return float(value)
	except (TypeError, ValueError):
		return default


def to_int(value: Any, default: int = 0) -> int:
	try:
		return int(value)
	except (TypeError, ValueError):
		return default


def to_str(value: Any, default: str = "") -> str:
	if value is None:
		return default
	return str(value)