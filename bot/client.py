"""
Low-level Binance Futures Testnet REST client.

Handles:
- HMAC-SHA256 request signing
- Timestamp synchronisation
- HTTP request/response lifecycle
- Structured logging of every outbound request and inbound response
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

from .logging_config import setup_logger, get_logger

# Initialise root logger (creates file + console handlers once).
setup_logger()
_log = get_logger("client")

BASE_URL = "https://demo-fapi.binance.com"
RECV_WINDOW = 5000  # milliseconds


class BinanceClientError(Exception):
    """Raised when the Binance API returns a non-2xx response or an error payload."""

    def __init__(self, code: int, message: str, raw: Optional[dict] = None):
        self.code = code
        self.message = message
        self.raw = raw or {}
        super().__init__(f"[{code}] {message}")


class NetworkError(Exception):
    """Raised on connection/timeout failures."""


class BinanceFuturesClient:
    """
    Thin wrapper around the Binance USDT-M Futures REST API.

    Parameters
    ----------
    api_key:    Your Binance Futures Testnet API key.
    api_secret: Your Binance Futures Testnet API secret.
    timeout:    HTTP request timeout in seconds (default 10).
    """

    def __init__(self, api_key: str, api_secret: str, timeout: int = 10):
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret.encode()
        self._timeout = timeout
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        _log.info("BinanceFuturesClient initialised — base URL: %s", BASE_URL)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _timestamp(self) -> int:
        resp = self._session.get(BASE_URL + "/fapi/v1/time", timeout=self._timeout)
        server_time = resp.json()["serverTime"]
        return server_time

    def _sign(self, params: Dict[str, Any]) -> str:
        query_string = urlencode(params)
        return hmac.new(self._api_secret, query_string.encode(), hashlib.sha256).hexdigest()

    def _signed_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        params["timestamp"] = self._timestamp()
        params["recvWindow"] = RECV_WINDOW
        params["signature"] = self._sign(params)
        return params

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = True,
    ) -> Dict[str, Any]:
        """
        Execute an HTTP request and return the parsed JSON body.

        Logs the full request params (DEBUG) and abbreviated response (INFO).
        """
        params = params or {}
        if signed:
            params = self._signed_params(params)

        url = BASE_URL + endpoint
        _log.debug(">>> %s %s | params: %s", method, endpoint, json.dumps(params))

        try:
            resp = self._session.request(
                method,
                url,
                params=params if method == "GET" else None,
                data=params if method != "GET" else None,
                timeout=self._timeout,
            )
        except requests.exceptions.ConnectionError as exc:
            _log.error("Network connection error: %s", exc)
            raise NetworkError(f"Connection failed: {exc}") from exc
        except requests.exceptions.Timeout as exc:
            _log.error("Request timed out after %ds: %s", self._timeout, exc)
            raise NetworkError(f"Request timed out: {exc}") from exc

        _log.debug(
            "<<< HTTP %s | %s | body: %s",
            resp.status_code,
            endpoint,
            resp.text[:500],
        )

        try:
            body = resp.json()
        except ValueError:
            _log.error("Non-JSON response from %s: %s", endpoint, resp.text[:200])
            raise BinanceClientError(-1, f"Non-JSON response: {resp.text[:200]}")

        if not resp.ok or isinstance(body, dict) and "code" in body and body["code"] != 200:
            code = body.get("code", resp.status_code)
            msg = body.get("msg", resp.reason)
            _log.error("API error — code: %s | msg: %s | endpoint: %s", code, msg, endpoint)
            raise BinanceClientError(code, msg, raw=body)

        _log.info("Request to %s succeeded (HTTP %s)", endpoint, resp.status_code)
        return body

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def get_server_time(self) -> int:
        """Return the Binance server time in milliseconds."""
        resp = self._request("GET", "/fapi/v1/time", signed=False)
        return resp["serverTime"]

    def get_exchange_info(self) -> Dict[str, Any]:
        """Return exchange info (symbols, filters, etc.)."""
        return self._request("GET", "/fapi/v1/exchangeInfo", signed=False)

    def get_account_info(self) -> Dict[str, Any]:
        """Return futures account details."""
        return self._request("GET", "/fapi/v2/account")

    def place_order(self, **kwargs: Any) -> Dict[str, Any]:
        """
        Submit a new order to /fapi/v1/order.

        All keyword arguments are forwarded as request parameters.
        Common keys: symbol, side, type, quantity, price, timeInForce.
        """
        _log.info(
            "Placing order — symbol: %s | side: %s | type: %s | qty: %s",
            kwargs.get("symbol"),
            kwargs.get("side"),
            kwargs.get("type"),
            kwargs.get("quantity"),
        )
        return self._request("POST", "/fapi/v1/order", params=kwargs)

    def get_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Query the status of an existing order."""
        return self._request(
            "GET", "/fapi/v1/order", params={"symbol": symbol, "orderId": order_id}
        )
