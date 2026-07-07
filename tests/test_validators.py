import pytest

from bot.validators import (
    ValidationError,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)


def test_validate_symbol_ok():
    assert validate_symbol("btcusdt") == "BTCUSDT"


def test_validate_symbol_empty():
    with pytest.raises(ValidationError):
        validate_symbol("")


def test_validate_symbol_invalid_chars():
    with pytest.raises(ValidationError):
        validate_symbol("BTC-USDT!!")


@pytest.mark.parametrize("side,expected", [("buy", "BUY"), ("SELL", "SELL")])
def test_validate_side_ok(side, expected):
    assert validate_side(side) == expected


def test_validate_side_invalid():
    with pytest.raises(ValidationError):
        validate_side("HOLD")


@pytest.mark.parametrize("ot", ["market", "LIMIT", "stop_market"])
def test_validate_order_type_ok(ot):
    assert validate_order_type(ot) == ot.upper()


def test_validate_order_type_invalid():
    with pytest.raises(ValidationError):
        validate_order_type("TRAILING")


def test_validate_quantity_ok():
    assert validate_quantity("0.01") == 0.01


def test_validate_quantity_zero():
    with pytest.raises(ValidationError):
        validate_quantity(0)


def test_validate_quantity_negative():
    with pytest.raises(ValidationError):
        validate_quantity(-5)


def test_validate_quantity_non_numeric():
    with pytest.raises(ValidationError):
        validate_quantity("abc")


def test_validate_price_market_returns_none():
    assert validate_price(None, "MARKET") is None


def test_validate_price_limit_missing():
    with pytest.raises(ValidationError):
        validate_price(None, "LIMIT")


def test_validate_price_limit_ok():
    assert validate_price("100.5", "LIMIT") == 100.5


def test_validate_stop_price_required_for_stop():
    with pytest.raises(ValidationError):
        validate_stop_price(None, "STOP")


def test_validate_stop_price_not_required_for_market():
    assert validate_stop_price(None, "MARKET") is None
