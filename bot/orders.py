import logging
from typing import Any, Dict, Optional

from bot.client import BinanceFuturesClient


LOGGER = logging.getLogger(__name__)


def _pick_first_non_empty(*values: Optional[str]) -> Optional[str]:
    for value in values:
        if value is None:
            continue
        normalized = str(value).strip()
        if normalized and normalized not in {"0", "0.0", "0.00000000"}:
            return normalized
    return None


def place_order_with_details(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
) -> Dict[str, Any]:
    order_response = client.place_order(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
    )

    order_id = order_response.get("orderId")
    detail_response = {}

    if order_id is not None:
        try:
            detail_response = client.get_order(symbol=symbol, order_id=int(order_id))
        except Exception as exc:
            # Keep command successful even if the detail call fails.
            LOGGER.warning("Could not fetch order details for orderId=%s: %s", order_id, exc)

    status = detail_response.get("status") or order_response.get("status")
    executed_qty = _pick_first_non_empty(
        detail_response.get("executedQty"),
        order_response.get("executedQty"),
        order_response.get("cumQty"),
    )
    avg_price = _pick_first_non_empty(
        detail_response.get("avgPrice"),
        order_response.get("avgPrice"),
    )

    return {
        "request": {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
            "price": price,
        },
        "response": order_response,
        "details": detail_response,
        "summary": {
            "orderId": order_id,
            "status": status,
            "executedQty": executed_qty,
            "avgPrice": avg_price,
        },
    }

