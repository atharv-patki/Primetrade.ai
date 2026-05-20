from decimal import Decimal, InvalidOperation


VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT"}


def normalize_symbol(symbol: str) -> str:
    if not symbol:
        raise ValueError("symbol is required")
    normalized = symbol.strip().upper()
    if not normalized.isalnum():
        raise ValueError("symbol must be alphanumeric (example: BTCUSDT)")
    return normalized


def normalize_side(side: str) -> str:
    if not side:
        raise ValueError("side is required")
    normalized = side.strip().upper()
    if normalized not in VALID_SIDES:
        raise ValueError(f"side must be one of: {', '.join(sorted(VALID_SIDES))}")
    return normalized


def normalize_order_type(order_type: str) -> str:
    if not order_type:
        raise ValueError("type is required")
    normalized = order_type.strip().upper()
    if normalized not in VALID_ORDER_TYPES:
        raise ValueError(
            f"type must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}"
        )
    return normalized


def _parse_positive_decimal(value: str, field_name: str) -> str:
    if value is None:
        raise ValueError(f"{field_name} is required")
    try:
        decimal_value = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{field_name} must be a valid number") from None
    if decimal_value <= 0:
        raise ValueError(f"{field_name} must be greater than 0")
    normalized = format(decimal_value, "f")
    if "." in normalized:
        normalized = normalized.rstrip("0").rstrip(".")
    return normalized


def normalize_quantity(quantity: str) -> str:
    return _parse_positive_decimal(quantity, "quantity")


def normalize_price(price: str) -> str:
    return _parse_positive_decimal(price, "price")
