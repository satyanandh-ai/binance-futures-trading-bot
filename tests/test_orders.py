from unittest.mock import MagicMock

from bot.client import BinanceAPIError
from bot.orders import OrderManager


def make_manager(place_order_return=None, place_order_side_effect=None):
    mock_client = MagicMock()
    if place_order_side_effect is not None:
        mock_client.place_order.side_effect = place_order_side_effect
    else:
        mock_client.place_order.return_value = place_order_return
    return OrderManager(mock_client), mock_client


def test_market_order_success():
    manager, client = make_manager(
        place_order_return={"orderId": 123, "status": "FILLED", "executedQty": "0.01"}
    )
    result = manager.build_and_place("btcusdt", "buy", "market", "0.01")

    assert result.success is True
    assert result.response["orderId"] == 123
    client.place_order.assert_called_once()
    call_kwargs = client.place_order.call_args.kwargs
    assert call_kwargs["symbol"] == "BTCUSDT"
    assert call_kwargs["side"] == "BUY"
    assert call_kwargs["order_type"] == "MARKET"


def test_limit_order_requires_price():
    manager, client = make_manager()
    result = manager.build_and_place("BTCUSDT", "SELL", "LIMIT", "0.01", price=None)

    assert result.success is False
    assert "Price is required" in result.error
    client.place_order.assert_not_called()


def test_limit_order_success():
    manager, client = make_manager(
        place_order_return={"orderId": 456, "status": "NEW", "price": "70000"}
    )
    result = manager.build_and_place("BTCUSDT", "SELL", "LIMIT", "0.02", price="70000")

    assert result.success is True
    assert result.response["status"] == "NEW"


def test_invalid_quantity_never_calls_api():
    manager, client = make_manager()
    result = manager.build_and_place("BTCUSDT", "BUY", "MARKET", "-1")

    assert result.success is False
    assert "greater than zero" in result.error
    client.place_order.assert_not_called()


def test_api_error_is_caught_and_reported():
    manager, client = make_manager(place_order_side_effect=BinanceAPIError("Insufficient margin"))
    result = manager.build_and_place("BTCUSDT", "BUY", "MARKET", "0.01")

    assert result.success is False
    assert "Insufficient margin" in result.error
