import argparse
import json
import logging
import os
import sys
from typing import Optional, Tuple

try:
    from dotenv import load_dotenv as _dotenv_load
except ImportError:
    _dotenv_load = None


def load_dotenv() -> bool:
    """Load .env via python-dotenv when available, else use a tiny local fallback."""
    if _dotenv_load is not None:
        return bool(_dotenv_load())

    env_path = ".env"
    if not os.path.exists(env_path):
        return False

    loaded = False
    with open(env_path, "r", encoding="utf-8") as env_file:
        for raw_line in env_file:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
                loaded = True
    return loaded

from bot.client import BinanceAPIError, BinanceFuturesClient, BinanceRequestError
from bot.logging_config import setup_logging
from bot.orders import place_order_with_details
from bot.validators import (
    normalize_order_type,
    normalize_price,
    normalize_quantity,
    normalize_side,
    normalize_symbol,
)


LOGGER = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Place MARKET/LIMIT orders on Binance Futures Testnet (USDT-M)."
    )
    parser.add_argument("--symbol", required=True, help="Trading symbol, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, help="BUY or SELL")
    parser.add_argument("--type", required=True, help="MARKET or LIMIT")
    parser.add_argument("--quantity", required=True, help="Order quantity, e.g. 0.001")
    parser.add_argument("--price", help="Price (required for LIMIT)")
    parser.add_argument(
        "--base-url",
        default="https://testnet.binancefuture.com",
        help="Binance Futures Testnet base URL",
    )
    parser.add_argument("--api-key", help="Override BINANCE_API_KEY env value")
    parser.add_argument("--api-secret", help="Override BINANCE_API_SECRET env value")
    parser.add_argument(
        "--log-file",
        default="logs/trading_bot.log",
        help="Path to log file",
    )
    return parser.parse_args()


def validate_inputs(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str],
) -> Tuple[str, str, str, str, Optional[str]]:
    normalized_symbol = normalize_symbol(symbol)
    normalized_side = normalize_side(side)
    normalized_order_type = normalize_order_type(order_type)
    normalized_quantity = normalize_quantity(quantity)

    normalized_price = None
    if normalized_order_type == "LIMIT":
        if price is None:
            raise ValueError("price is required when type=LIMIT")
        normalized_price = normalize_price(price)
    elif price is not None:
        LOGGER.info("price was provided for MARKET order and will be ignored")

    return (
        normalized_symbol,
        normalized_side,
        normalized_order_type,
        normalized_quantity,
        normalized_price,
    )


def print_order_output(result: dict) -> None:
    request_data = result["request"]
    summary = result["summary"]
    response = result["response"]
    details = result["details"]

    print("\nOrder Request Summary")
    print("---------------------")
    print(f"Symbol   : {request_data['symbol']}")
    print(f"Side     : {request_data['side']}")
    print(f"Type     : {request_data['type']}")
    print(f"Quantity : {request_data['quantity']}")
    if request_data.get("price") is not None:
        print(f"Price    : {request_data['price']}")

    print("\nOrder Response Details")
    print("----------------------")
    print(f"orderId     : {summary.get('orderId')}")
    print(f"status      : {summary.get('status')}")
    print(f"executedQty : {summary.get('executedQty')}")
    print(f"avgPrice    : {summary.get('avgPrice')}")

    print("\nRaw Response")
    print("------------")
    print(json.dumps(response, indent=2))
    if details:
        print("\nFetched Order Details")
        print("---------------------")
        print(json.dumps(details, indent=2))

    status = str(summary.get("status") or "").upper()
    if summary.get("orderId") and status not in {"REJECTED", "EXPIRED"}:
        print("\nResult: SUCCESS - Order submitted.")
    else:
        print("\nResult: FAILURE - Order was not accepted as expected.")


def main() -> int:
    args = parse_args()
    setup_logging(args.log_file)
    load_dotenv()

    try:
        symbol, side, order_type, quantity, price = validate_inputs(
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=args.quantity,
            price=args.price,
        )
    except ValueError as exc:
        LOGGER.error("Input validation failed: %s", exc)
        print(f"Result: FAILURE - Invalid input. {exc}")
        return 2

    api_key = args.api_key or os.getenv("BINANCE_API_KEY")
    api_secret = args.api_secret or os.getenv("BINANCE_API_SECRET")
    if not api_key or not api_secret:
        msg = (
            "BINANCE_API_KEY and BINANCE_API_SECRET are required. "
            "Set them in environment variables or pass --api-key and --api-secret."
        )
        LOGGER.error(msg)
        print(f"Result: FAILURE - {msg}")
        return 2

    client = BinanceFuturesClient(
        api_key=api_key,
        api_secret=api_secret,
        base_url=args.base_url,
    )

    try:
        result = place_order_with_details(
            client=client,
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
        )
        print_order_output(result)
        return 0
    except BinanceAPIError as exc:
        LOGGER.error("Binance API error: %s | payload=%s", exc, exc.payload)
        print(f"Result: FAILURE - Binance API error. {exc}")
        return 1
    except BinanceRequestError as exc:
        LOGGER.error("Network/request error: %s", exc)
        print(f"Result: FAILURE - Network/request error. {exc}")
        return 1
    except Exception as exc:
        LOGGER.exception("Unexpected error")
        print(f"Result: FAILURE - Unexpected error. {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
