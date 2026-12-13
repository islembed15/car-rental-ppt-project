"""Tests for the multi-garage feature: pickup, one-way returns and capacity."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.exceptions import GarageFullError, WrongGarageError
from app.models.rental import ONE_WAY_FEE

TODAY = date.today()
END = TODAY + timedelta(2)


def test_pickup_from_wrong_garage_raises(agency, customer, economy, chicago):
    """The car is in New York, so it cannot be picked up in Chicago."""
    with pytest.raises(WrongGarageError) as info:
        agency.rent_car(customer.id, economy.id, chicago.id, chicago.id, TODAY, END)
    assert "New York Central" in str(info.value)  # tells where the car really is
    assert economy.is_available()


def test_return_to_same_garage_has_no_fee(agency, customer, economy, ny):
    """Same pickup and return garage: no one-way fee, the car stays put."""
    rental = agency.rent_car(customer.id, economy.id, ny.id, ny.id, TODAY, END)
    agency.return_car(rental.id, END)
    assert not rental.is_one_way()
    assert rental.calculate_one_way_fee() == Decimal("0.00")
    assert economy.garage_id == ny.id
    assert economy.is_available()


def test_one_way_return_adds_fee_and_moves_car(agency, customer, economy, ny, chicago):
    """Returning to another garage adds ONE_WAY_FEE and moves the car there."""
    rental = agency.rent_car(customer.id, economy.id, ny.id, chicago.id, TODAY, END)
    agency.return_car(rental.id, END)
    assert rental.is_one_way()
    assert rental.calculate_one_way_fee() == ONE_WAY_FEE
    assert rental.total_cost == Decimal("80.00") + ONE_WAY_FEE
    assert economy.garage_id == chicago.id
    assert ny.car_count() == 0
    assert chicago.car_count() == 1


def test_changing_return_garage_at_return_time(
    agency, customer, economy, suv, ny, chicago
):
    """Planned one-way to Chicago, but returned to New York: no fee, stays in NY."""
    rental = agency.rent_car(customer.id, economy.id, ny.id, chicago.id, TODAY, END)
    assert rental.is_one_way()
    agency.return_car(rental.id, END, return_garage_id=ny.id)
    assert rental.return_garage_id == ny.id
    assert rental.calculate_one_way_fee() == Decimal("0.00")
    assert economy.garage_id == ny.id


def test_changing_to_another_different_garage(
    agency, customer, economy, ny, boston, chicago
):
    """Planned NY -> NY, actually returned to Chicago: fee charged, car moves."""
    rental = agency.rent_car(customer.id, economy.id, ny.id, ny.id, TODAY, END)
    agency.return_car(rental.id, END, return_garage_id=chicago.id)
    assert rental.calculate_one_way_fee() == ONE_WAY_FEE
    assert economy.garage_id == chicago.id


def test_return_to_full_garage_raises(agency, customer, economy, luxury, ny, boston):
    """Boston is full: the return fails, the rental stays open, car stays rented."""
    assert not boston.has_space()
    rental = agency.rent_car(customer.id, economy.id, ny.id, boston.id, TODAY, END)
    with pytest.raises(GarageFullError):
        agency.return_car(rental.id, END)
    assert rental.is_active()
    assert rental.total_cost is None
    assert economy.status == "rented"
    assert economy.garage_id == ny.id
    # The client can still bring it back to New York afterwards.
    agency.return_car(rental.id, END, return_garage_id=ny.id)
    assert not rental.is_active()


def test_car_listed_in_new_garage_after_one_way(agency, customer, economy, ny, chicago):
    """After a one-way return the car is searchable in the return garage only."""
    rental = agency.rent_car(customer.id, economy.id, ny.id, chicago.id, TODAY, END)
    agency.return_car(rental.id, END)
    in_chicago = agency.search_available_cars(garage_id=chicago.id)
    in_ny = agency.search_available_cars(garage_id=ny.id)
    assert economy in in_chicago
    assert economy not in in_ny


def test_rented_car_keeps_its_space(agency, customer, economy, ny):
    """While rented, a car still counts in its pickup garage."""
    agency.rent_car(customer.id, economy.id, ny.id, ny.id, TODAY, END)
    assert ny.car_count() == 1
    assert ny.get_available_cars() == []


def test_capacity_boundary(agency, ny):
    """has_space is True up to capacity - 1 cars and False at capacity."""
    assert ny.car_count() == 0 and ny.has_space()
    agency.add_car("economy", "C-1", "Kia", "Rio", 2020, "30", ny.id)
    assert ny.car_count() == 1 and ny.has_space()
    agency.add_car("economy", "C-2", "Kia", "Rio", 2020, "30", ny.id)
    assert ny.car_count() == 2 and not ny.has_space()
    with pytest.raises(GarageFullError):
        agency.add_car("economy", "C-3", "Kia", "Rio", 2020, "30", ny.id)


def test_search_filters(agency, economy, suv, luxury, ny):
    """Search filters by garage, state, type and maximum rate."""
    assert set(agency.search_available_cars(state="new york")) == {economy, suv}
    assert agency.search_available_cars(car_type="luxury") == [luxury]
    assert agency.search_available_cars(max_rate=50) == [economy]
    assert agency.search_available_cars(garage_id=ny.id, car_type="suv") == [suv]


def test_quote_matches_final_bill(agency, customer, suv, ny, chicago):
    """The price preview equals the cost charged on an on-time return."""
    quote = agency.quote_rental(suv.id, ny.id, chicago.id, TODAY, END)
    assert quote["one_way_fee"] == ONE_WAY_FEE
    rental = agency.rent_car(customer.id, suv.id, ny.id, chicago.id, TODAY, END)
    agency.return_car(rental.id, END)
    assert rental.total_cost == quote["total"]


@pytest.mark.parametrize(
    "name, location, state, capacity",
    [
        ("", "1 Road", "Texas", 3),
        ("G", "", "Texas", 3),
        ("G", "1 Road", " ", 3),
        ("G", "1 Road", "Texas", 0),
    ],
)
def test_invalid_garage_rejected(agency, name, location, state, capacity):
    """Every garage needs a name, location, state and a positive capacity."""
    with pytest.raises(ValueError):
        agency.add_garage(name, location, state, capacity)


def test_duplicate_garage_name_rejected(agency, ny):
    """Garage names are unique (case-insensitive)."""
    with pytest.raises(ValueError):
        agency.add_garage("new york central", "Elsewhere", "New York", 5)


def test_return_options(agency, customer, economy, suv, luxury, ny, boston, chicago):
    """NY is full but holds the car's space; Boston is full; Chicago has room."""
    rental = agency.rent_car(customer.id, economy.id, ny.id, ny.id, TODAY, END)
    options = {o["name"]: o for o in agency.return_options(rental.id)}
    assert not ny.has_space()
    assert options["New York Central"]["can_accept"] is True
    assert options["New York Central"]["is_planned"] is True
    assert options["New York Central"]["one_way_fee"] == Decimal("0.00")
    assert options["Boston Back Bay"]["can_accept"] is False
    assert options["Chicago Loop"]["can_accept"] is True
    assert options["Chicago Loop"]["one_way_fee"] == ONE_WAY_FEE
