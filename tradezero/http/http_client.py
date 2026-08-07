from __future__ import annotations

import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from tradezero.config import TradeZeroConfig
from tradezero.exceptions import NetworkError, api_error_from_status


class HTTPClient:
	"""Small HTTP wrapper for authenticated TradeZero REST requests."""

	def __init__(self, config: TradeZeroConfig):
		self._config = config

	@property
	def config(self) -> TradeZeroConfig:
		return self._config

	def get(self, path: str, *, params: dict[str, Any] | None = None) -> Any:
		return self.request("GET", path, params=params)

	def post(
		self,
		path: str,
		*,
		params: dict[str, Any] | None = None,
		json_body: dict[str, Any] | None = None,
		form_body: dict[str, Any] | None = None,
	) -> Any:
		return self.request(
			"POST",
			path,
			params=params,
			json_body=json_body,
			form_body=form_body,
		)

	def delete(
		self,
		path: str,
		*,
		params: dict[str, Any] | None = None,
		json_body: dict[str, Any] | None = None,
		form_body: dict[str, Any] | None = None,
	) -> Any:
		return self.request(
			"DELETE",
			path,
			params=params,
			json_body=json_body,
			form_body=form_body,
		)

	def request(
		self,
		method: str,
		path: str,
		*,
		params: dict[str, Any] | None = None,
		json_body: dict[str, Any] | None = None,
		form_body: dict[str, Any] | None = None,
	) -> Any:
		url = self._build_url(path, params)
		headers = {
			"Accept": "application/json",
			"TZ-API-KEY-ID": self._config.api_key_id,
			"TZ-API-SECRET-KEY": self._config.api_secret_key,
			"User-Agent": self._config.user_agent,
		}

		data: bytes | None = None
		if json_body is not None and form_body is not None:
			raise ValueError("Use either json_body or form_body, not both.")

		if json_body is not None:
			headers["Content-Type"] = "application/json"
			data = json.dumps(json_body).encode("utf-8")
		elif form_body is not None:
			headers["Content-Type"] = "application/x-www-form-urlencoded"
			data = urlencode(form_body, doseq=True).encode("utf-8")

		request = Request(url=url, data=data, method=method.upper(), headers=headers)

		try:
			with urlopen(request, timeout=self._config.timeout) as response:
				raw = response.read().decode("utf-8")
				if not raw:
					return None

				if "application/json" in response.headers.get("Content-Type", ""):
					return json.loads(raw)
				return raw
		except HTTPError as exc:
			response_data: dict[str, Any] | None = None
			try:
				raw_error = exc.read().decode("utf-8")
				response_data = json.loads(raw_error) if raw_error else None
			except Exception:
				response_data = None
			raise api_error_from_status(
				status_code=exc.code,
				response_data=response_data,
			) from exc
		except (URLError, TimeoutError, OSError) as exc:
			raise NetworkError("Unable to reach TradeZero API.", cause=exc) from exc

	def _build_url(self, path: str, params: dict[str, Any] | None = None) -> str:
		normalized_path = path if path.startswith("/") else f"/{path}"
		base = self._config.base_url.rstrip("/")
		url = f"{base}{normalized_path}"

		if not params:
			return url

		query = urlencode(params, doseq=True)
		return f"{url}?{query}"
