"""Tests for renting rules: availability, ids, dates and reports."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.exceptions import (
    CarNotAvailableError,
    InvalidDateError,
    NotFoundError,
    RentalAlreadyClosedError,
)

TODAY = date.today()


def rent(agency, customer, car, start=TODAY, end=TODAY + timedelta(2)):
    """Rent ``car`` from its own garage back to the same garage."""
    return agency.rent_car(
        customer.id, car.id, car.garage_id, car.garage_id, start, end
    )


def test_rent_marks_car_rented(agency, customer, economy):
    """A successful rental creates an active rental and marks the car rented."""
    rental = rent(agency, customer, economy)
    assert rental.is_active()
    assert economy.status == "rented"
    assert customer.get_active_rentals() == [rental]


def test_renting_unavailable_car_raises(agency, customer, economy):
    """A car that is already rented cannot be rented again."""
    rent(agency, customer, economy)
    with pytest.raises(CarNotAvailableError):
        rent(agency, customer, economy)


def test_renting_car_in_maintenance_raises(agency, session, customer, economy):
    """A car in maintenance cannot be rented."""
    economy.mark_maintenance()
    session.commit()
    with pytest.raises(CarNotAvailableError):
        rent(agency, customer, economy)


@pytest.mark.parametrize("field", ["customer", "car", "pickup", "return"])
def test_unknown_id_raises_not_found(agency, customer, economy, field):
    """Each unknown id gives NotFoundError."""
    ids = {
        "customer": customer.id,
        "car": economy.id,
        "pickup": economy.garage_id,
        "return": economy.garage_id,
    }
    ids[field] = 999
    with pytest.raises(NotFoundError):
        agency.rent_car(
            ids["customer"],
            ids["car"],
            ids["pickup"],
            ids["return"],
            TODAY,
            TODAY + timedelta(1),
        )


def test_return_unknown_rental_raises(agency):
    """Returning a rental id that does not exist gives NotFoundError."""
    with pytest.raises(NotFoundError):
        agency.return_car(999, TODAY)


def test_end_before_start_raises(agency, customer, economy):
    """The expected return date cannot be before the start date."""
    with pytest.raises(InvalidDateError):
        rent(agency, customer, economy, end=TODAY - timedelta(1))


def test_start_in_the_past_raises(agency, customer, economy):
    """A rental cannot start in the past."""
    with pytest.raises(InvalidDateError):
        rent(agency, customer, economy, start=TODAY - timedelta(1))


def test_returning_twice_raises(agency, customer, economy):
    """A closed rental cannot be returned again."""
    rental = rent(agency, customer, economy)
    agency.return_car(rental.id, TODAY + timedelta(2))
    with pytest.raises(RentalAlreadyClosedError):
        agency.return_car(rental.id, TODAY + timedelta(2))


def test_customer_total_spent(agency, customer, economy, suv):
    """total_spent adds up the closed rentals only."""
    first = rent(agency, customer, economy)  # 2 days x 40 = 80
    rent(agency, customer, suv)  # still active, not counted
    agency.return_car(first.id, TODAY + timedelta(2))
    assert customer.total_spent() == Decimal("80.00")


def test_duplicate_customer_rejected(agency, customer):
    """Email and licence number must be unique."""
    with pytest.raises(ValueError):
        agency.register_customer("Other", "jane@example.com", "1", "OTHER-1")
    with pytest.raises(ValueError):
        agency.register_customer("Other", "other@example.com", "1", "LIC-12345")


def test_add_car_validation(agency, ny):
    """Unknown types, bad rates and duplicate plates are rejected."""
    agency.add_car("economy", "X-1", "Kia", "Rio", 2020, "30", ny.id)
    with pytest.raises(ValueError):
        agency.add_car("truck", "X-2", "Volvo", "FH", 2020, "90", ny.id)
    with pytest.raises(ValueError):
        agency.add_car("suv", "X-3", "Kia", "Sportage", 2020, "-5", ny.id)
    with pytest.raises(ValueError):
        agency.add_car("suv", "x-1", "Kia", "Sportage", 2020, "50", ny.id)
    with pytest.raises(NotFoundError):
        agency.add_car("suv", "X-4", "Kia", "Sportage", 2020, "50", 999)


def test_report(agency, customer, economy, suv, ny, chicago):
    """The report counts revenue, active rentals and one-way statistics."""
    one_way = agency.rent_car(
        customer.id, economy.id, ny.id, chicago.id, TODAY, TODAY + timedelta(2)
    )
    rent(agency, customer, suv)
    agency.return_car(one_way.id, TODAY + timedelta(2))

    report = agency.generate_report()
    assert report["total_revenue"] == Decimal("130.00")  # 80 + 50 one-way fee
    assert report["active_rentals_count"] == 1
    assert report["one_way_rentals_count"] == 1
    assert report["one_way_revenue"] == Decimal("50.00")
    assert report["cars_per_garage"] == {"Chicago Loop": 1, "New York Central": 1}
    assert report["most_popular_pickup_garage"] == "New York Central"
    assert report["most_popular_return_garage"] == "Chicago Loop"
