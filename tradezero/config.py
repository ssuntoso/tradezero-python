from __future__ import annotations

from dataclasses import dataclass
import os

from ._version import __version__
from .exceptions import ConfigurationError


DEFAULT_BASE_URL = "https://webapi.tradezero.com"


@dataclass(frozen=True)
class TradeZeroConfig:
	"""Configuration used by the TradeZero SDK client."""

	api_key_id: str
	api_secret_key: str
	base_url: str = DEFAULT_BASE_URL
	timeout: float = 30.0
	user_agent: str = f"tradezero-python/{__version__}"

	def __post_init__(self) -> None:
		if not self.api_key_id.strip():
			raise ConfigurationError("api_key_id is required.")
		if not self.api_secret_key.strip():
			raise ConfigurationError("api_secret_key is required.")
		if not self.base_url.startswith("http"):
			raise ConfigurationError("base_url must start with http or https.")
		if self.timeout <= 0:
			raise ConfigurationError("timeout must be greater than zero.")

	@classmethod
	def from_env(cls) -> "TradeZeroConfig":
		"""Create a config from standard environment variables."""
		api_key_id = os.getenv("TZ_API_KEY_ID", "")
		api_secret_key = os.getenv("TZ_API_SECRET_KEY", "") or os.getenv("TZ_API_SECRET", "")
		base_url = os.getenv("TZ_BASE_URL", DEFAULT_BASE_URL)
		timeout_raw = os.getenv("TZ_TIMEOUT", "30")

		try:
			timeout = float(timeout_raw)
		except ValueError as exc:
			raise ConfigurationError("TZ_TIMEOUT must be numeric.") from exc

		return cls(
			api_key_id=api_key_id,
			api_secret_key=api_secret_key,
			base_url=base_url,
			timeout=timeout,
		)
