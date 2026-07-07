"""
Order placement logic — sits between the CLI and the raw API client.

Responsible for: validating input, building a clean "order request"
summary, calling the client, and translating both successes and
failures into a consistent result shape the CLI/display layer can render.
"""

from dataclasses import dataclass, field
from typing import Optional

from bot.client import BinanceAPIError, FuturesTestnetClient
from bot.logging_config import get_logger
from bot.validators import (
    ValidationError,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

logger = get_logger()


@dataclass
class OrderResult:
    success: bool
    request: dict
    response: Optional[dict] = None
    error: Optional[str] = None
    extra: dict = field(default_factory=dict)


class OrderManager:
    """High-level order operations used by every CLI command that trades."""

    def __init__(self, client: FuturesTestnetClient):
        self.client = client

    def build_and_place(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity,
        price=None,
        stop_price=None,
    ) -> OrderResult:
        # --- Validation layer -------------------------------------------------
        try:
            symbol = validate_symbol(symbol)
            side = validate_side(side)
            order_type = validate_order_type(order_type)
            quantity = validate_quantity(quantity)
            price = validate_price(price, order_type)
            stop_price = validate_stop_price(stop_price, order_type)
        except ValidationError as exc:
            logger.warning("VALIDATION FAILED: %s", exc)
            return OrderResult(
                success=False,
                request={
                    "symbol": symbol,
                    "side": side,
                    "type": order_type,
                    "quantity": quantity,
                    "price": price,
                    "stopPrice": stop_price,
                },
                error=str(exc),
            )

        request = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
            "price": price,
            "stopPrice": stop_price,
        }

        # --- API call layer -----------------------------------------------------
        try:
            response = self.client.place_order(
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price,
                stop_price=stop_price,
            )
            logger.info("ORDER PLACED symbol=%s side=%s type=%s orderId=%s", symbol, side, order_type, response.get("orderId"))
            return OrderResult(success=True, request=request, response=response)

        except BinanceAPIError as exc:
            logger.error("ORDER FAILED symbol=%s side=%s type=%s error=%s", symbol, side, order_type, exc)
            return OrderResult(success=False, request=request, error=str(exc))
