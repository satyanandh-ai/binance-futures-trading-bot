"""
Thin, dependency-light wrapper around the Binance Futures (USDT-M) Testnet
REST API.

Implemented with raw `requests` + HMAC-SHA256 signing (rather than the
python-binance SDK) so the authentication flow is fully transparent and
easy to audit/extend. Every request and response is logged.
"""

import hashlib
import hmac
import time
from typing import Optional
from urllib.parse import urlencode

import requests

from bot.logging_config import get_logger

logger = get_logger()


class BinanceAPIError(Exception):
    """Raised when Binance returns a non-2xx response or a network error occurs."""

    def __init__(self, message: str, status_code: Optional[int] = None, payload: Optional[dict] = None):
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload


class FuturesTestnetClient:
    """Minimal signed REST client for Binance Futures (USDT-M) Testnet."""

    BASE_URL = "https://testnet.binancefuture.com"

    def __init__(self, api_key: str, api_secret: str, timeout: int = 10):
        if not api_key or not api_secret:
            raise ValueError(
                "API key/secret missing. Set BINANCE_TESTNET_API_KEY and "
                "BINANCE_TESTNET_API_SECRET (see .env.example)."
            )
        self.api_key = api_key
        self.api_secret = api_secret.encode()
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #
    def _sign(self, params: dict) -> dict:
        params = dict(params)
        params["timestamp"] = int(time.time() * 1000)
        params.setdefault("recvWindow", 5000)
        query_string = urlencode(params, doseq=True)
        signature = hmac.new(self.api_secret, query_string.encode(), hashlib.sha256).hexdigest()
        params["signature"] = signature
        return params

    def _request(self, method: str, path: str, signed: bool = True, params: Optional[dict] = None) -> dict:
        params = params or {}
        url = f"{self.BASE_URL}{path}"
        if signed:
            params = self._sign(params)

        logger.info("REQUEST %s %s params=%s", method, path, _redact(params))

        try:
            response = self.session.request(method, url, params=params, timeout=self.timeout)
        except requests.exceptions.RequestException as exc:
            logger.error("NETWORK ERROR %s %s: %s", method, path, exc)
            raise BinanceAPIError(f"Network error calling {path}: {exc}") from exc

        try:
            data = response.json()
        except ValueError:
            data = {"raw": response.text}

        if response.status_code >= 400:
            logger.error(
                "API ERROR %s %s status=%s response=%s", method, path, response.status_code, data
            )
            msg = data.get("msg", "Unknown error") if isinstance(data, dict) else str(data)
            raise BinanceAPIError(msg, status_code=response.status_code, payload=data)

        logger.info("RESPONSE %s %s status=%s body=%s", method, path, response.status_code, data)
        return data

    # ------------------------------------------------------------------ #
    # Public endpoints used by the bot
    # ------------------------------------------------------------------ #
    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None,
        time_in_force: str = "GTC",
    ) -> dict:
        params = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }
        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = time_in_force
        elif order_type in ("STOP", "STOP_MARKET"):
            params["stopPrice"] = stop_price
            if order_type == "STOP":
                params["price"] = price
                params["timeInForce"] = time_in_force

        return self._request("POST", "/fapi/v1/order", signed=True, params=params)

    def get_account(self) -> dict:
        return self._request("GET", "/fapi/v2/account", signed=True)

    def get_balance(self) -> list:
        return self._request("GET", "/fapi/v2/balance", signed=True)

    def get_position_risk(self, symbol: Optional[str] = None) -> list:
        params = {"symbol": symbol} if symbol else {}
        return self._request("GET", "/fapi/v2/positionRisk", signed=True, params=params)

    def get_open_orders(self, symbol: Optional[str] = None) -> list:
        params = {"symbol": symbol} if symbol else {}
        return self._request("GET", "/fapi/v1/openOrders", signed=True, params=params)

    def get_all_orders(self, symbol: str, limit: int = 20) -> list:
        params = {"symbol": symbol, "limit": limit}
        return self._request("GET", "/fapi/v1/allOrders", signed=True, params=params)


def _redact(params: dict) -> dict:
    """Never write the signature (or key) into the log file verbatim."""
    redacted = dict(params)
    if "signature" in redacted:
        redacted["signature"] = "***REDACTED***"
    return redacted
