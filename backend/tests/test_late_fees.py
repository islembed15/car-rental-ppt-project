"""Tests for late fees and return dates."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.exceptions import InvalidDateError

TODAY = date.today()


def rent(agency, customer, car, days=3):
    """Rent ``car`` from its own garage back to the same garage."""
    return agency.rent_car(
        customer.id,
        car.id,
        car.garage_id,
        car.garage_id,
        TODAY,
        TODAY + timedelta(days),
    )


def test_on_time_return_has_no_late_fee(agency, customer, economy):
    """Returning on the expected date costs only the base price."""
    rental = rent(agency, customer, economy)
    agency.return_car(rental.id, TODAY + timedelta(3))
    assert rental.calculate_late_fee() == Decimal("0.00")
    assert rental.total_cost == Decimal("120.00")


def test_early_return_still_charges_planned_days(agency, customer, economy):
    """Returning early does not reduce the price."""
    rental = rent(agency, customer, economy)
    agency.return_car(rental.id, TODAY + timedelta(1))
    assert rental.total_cost == Decimal("120.00")


def test_three_days_late(agency, customer, economy):
    """3 extra days x 40.00 x 1.5 = 180.00 late fee."""
    rental = rent(agency, customer, economy)
    agency.return_car(rental.id, TODAY + timedelta(6))
    assert rental.calculate_late_fee() == Decimal("180.00")
    assert rental.total_cost == Decimal("300.00")


def test_return_before_start_date_raises(agency, customer, economy):
    """A return date before the start date is rejected and nothing changes."""
    rental = rent(agency, customer, economy)
    with pytest.raises(InvalidDateError):
        agency.return_car(rental.id, TODAY - timedelta(1))
    assert rental.is_active()
    assert economy.status == "rented"


def test_same_day_rental_counts_as_one_day(agency, customer, economy):
    """Start date == expected return date is charged as 1 day."""
    rental = rent(agency, customer, economy, days=0)
    assert rental.get_days() == 1
    agency.return_car(rental.id, TODAY)
    assert rental.total_cost == Decimal("40.00")
