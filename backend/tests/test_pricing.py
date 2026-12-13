"""Tests for the price rules of each car type (polymorphism)."""

from decimal import Decimal

import pytest

from app.models.car import SUV, EconomyCar, LuxuryCar


def make(car_class, rate="100.00"):
    """Build an unsaved car of ``car_class`` with the given daily rate."""
    return car_class(
        plate_number="T-1", brand="B", model="M", year=2022, daily_rate=Decimal(rate)
    )


@pytest.mark.parametrize(
    "car_class, days, expected",
    [
        (EconomyCar, 1, "100.00"),
        (EconomyCar, 6, "600.00"),
        (EconomyCar, 7, "630.00"),  # 10% discount from 7 days
        (EconomyCar, 10, "900.00"),
        (SUV, 1, "115.00"),  # 100 + 15 surcharge
        (SUV, 3, "345.00"),
        (LuxuryCar, 1, "250.00"),  # minimum 2 days x 1.25
        (LuxuryCar, 2, "250.00"),
        (LuxuryCar, 4, "500.00"),
    ],
)
def test_price_per_car_type(car_class, days, expected):
    """Each subclass applies its own pricing rule."""
    assert make(car_class).calculate_price(days) == Decimal(expected)


def test_same_days_give_different_prices_per_type():
    """Polymorphism: the same call gives a different price for each type."""
    prices = {cls: make(cls).calculate_price(3) for cls in (EconomyCar, SUV, LuxuryCar)}
    assert len(set(prices.values())) == 3


@pytest.mark.parametrize("car_class", [EconomyCar, SUV, LuxuryCar])
@pytest.mark.parametrize("days", [0, -2])
def test_less_than_one_day_raises(car_class, days):
    """A rental of 0 or negative days is rejected."""
    with pytest.raises(ValueError):
        make(car_class).calculate_price(days)


def test_price_is_rounded_to_cents():
    """Prices are always returned with exactly 2 decimal places."""
    price = make(EconomyCar, "33.33").calculate_price(7)
    assert price == Decimal("209.98")
    assert price.as_tuple().exponent == -2
