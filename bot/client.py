import hashlib
import hmac
import logging
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests


LOGGER = logging.getLogger(__name__)


class BinanceAPIError(Exception):
    """Raised when Binance returns an error response."""

    def __init__(
        self,
        status_code: int,
        binance_code: Optional[int],
        message: str,
        payload: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.status_code = status_code
        self.binance_code = binance_code
        self.message = message
        self.payload = payload or {}
        super().__init__(
            f"Binance API error (HTTP {status_code}, code={binance_code}): {message}"
        )


class BinanceRequestError(Exception):
    """Raised when a network/client issue occurs while calling Binance."""


class BinanceFuturesClient:
    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = "https://testnet.binancefuture.com",
        timeout_seconds: int = 15,
    ) -> None:
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.session = requests.Session()

    def _sign_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        signed_params = dict(params)
        signed_params["timestamp"] = int(time.time() * 1000)
        signed_params["recvWindow"] = 5000
        query_string = urlencode(signed_params, doseq=True)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        signed_params["signature"] = signature
        return signed_params

    def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Dict[str, Any]:
        request_params = params or {}
        if signed:
            request_params = self._sign_params(request_params)

        url = f"{self.base_url}{path}"
        headers = {"X-MBX-APIKEY": self.api_key}

        LOGGER.info(
            "API request | method=%s url=%s signed=%s params=%s",
            method,
            url,
            signed,
            request_params,
        )

        try:
            response = self.session.request(
                method=method.upper(),
                url=url,
                headers=headers,
                params=request_params,
                timeout=self.timeout_seconds,
            )
        except requests.RequestException as exc:
            LOGGER.exception("Network failure while calling Binance")
            raise BinanceRequestError(f"Network error: {exc}") from exc

        try:
            payload = response.json()
        except ValueError:
            payload = {"raw": response.text}

        LOGGER.info(
            "API response | status_code=%s payload=%s",
            response.status_code,
            payload,
        )

        if response.status_code >= 400:
            binance_code = payload.get("code") if isinstance(payload, dict) else None
            message = (
                payload.get("msg", "Unknown Binance API error")
                if isinstance(payload, dict)
                else "Non-JSON error response from Binance"
            )
            LOGGER.error(
                "Binance API returned error | status_code=%s code=%s message=%s",
                response.status_code,
                binance_code,
                message,
            )
            raise BinanceAPIError(response.status_code, binance_code, message, payload)

        if not isinstance(payload, dict):
            raise BinanceRequestError("Unexpected Binance response format (not JSON)")

        return payload

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str,
        price: Optional[str] = None,
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
            "newOrderRespType": "RESULT",
        }
        if order_type == "LIMIT":
            params["timeInForce"] = "GTC"
            params["price"] = price
        return self._request("POST", "/fapi/v1/order", params=params, signed=True)

    def get_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        return self._request(
            "GET",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )

