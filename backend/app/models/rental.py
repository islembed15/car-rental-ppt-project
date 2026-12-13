"""The Rental model: one customer renting one car between two garages.

Pricing rules (all in Python, never in the frontend):

* The car is charged for the *planned* number of days (``get_days``), using
  its own ``calculate_price`` rule (economy discount, SUV surcharge, ...).
  Returning early does not reduce the price.
* Every day after the expected return date costs
  ``daily_rate * LATE_FEE_MULTIPLIER``.
* Returning the car to a different garage than the pickup garage
  (a one-way rental) adds a flat ``ONE_WAY_FEE``.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.exceptions import InvalidDateError, RentalAlreadyClosedError
from app.models.car import to_money

if TYPE_CHECKING:
    from app.models.car import Car
    from app.models.customer import Customer
    from app.models.garage import Garage

ONE_WAY_FEE = Decimal("50.00")
LATE_FEE_MULTIPLIER = Decimal("1.5")
ZERO = Decimal("0.00")


def planned_days(start_date: date, expected_return_date: date) -> int:
    """Return the number of days charged between two dates.

    A same-day rental (start == expected return) counts as 1 day, because the
    client still had the car for that day.
    """
    return max((expected_return_date - start_date).days, 1)


def one_way_fee_for(pickup_garage_id: int, return_garage_id: int) -> Decimal:
    """Return ``ONE_WAY_FEE`` if the two garages differ, otherwise 0."""
    return ONE_WAY_FEE if pickup_garage_id != return_garage_id else ZERO


class Rental(Base):
    """A rental contract. ``actual_return_date`` is empty while it is active."""

    __tablename__ = "rentals"

    id: Mapped[int] = mapped_column(primary_key=True)
    car_id: Mapped[int] = mapped_column(ForeignKey("cars.id"))
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    start_date: Mapped[date]
    expected_return_date: Mapped[date]
    actual_return_date: Mapped[date | None]
    pickup_garage_id: Mapped[int] = mapped_column(ForeignKey("garages.id"))
    return_garage_id: Mapped[int] = mapped_column(ForeignKey("garages.id"))
    total_cost: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))

    car: Mapped[Car] = relationship(back_populates="rentals")
    customer: Mapped[Customer] = relationship(back_populates="rentals")
    pickup_garage: Mapped[Garage] = relationship(
        back_populates="pickups", foreign_keys=[pickup_garage_id]
    )
    return_garage: Mapped[Garage] = relationship(
        back_populates="returns", foreign_keys=[return_garage_id]
    )

    def get_days(self) -> int:
        """Return the planned number of days (at least 1)."""
        return planned_days(self.start_date, self.expected_return_date)

    def base_price(self) -> Decimal:
        """Return the car's price for the planned days (no fees)."""
        return self.car.calculate_price(self.get_days())

    def days_late(self, return_date: date) -> int:
        """Return how many days after the expected date the car came back."""
        return max((return_date - self.expected_return_date).days, 0)

    def calculate_late_fee(self, return_date: date | None = None) -> Decimal:
        """Return ``extra days * daily rate * LATE_FEE_MULTIPLIER``.

        If no date is given, the actual return date is used (0 while active).
        """
        if return_date is None:
            return_date = self.actual_return_date
        if return_date is None:
            return ZERO
        extra_days = self.days_late(return_date)
        return to_money(Decimal(self.car.daily_rate) * extra_days * LATE_FEE_MULTIPLIER)

    def is_one_way(self) -> bool:
        """Return True if the car goes back to a different garage."""
        return self._pickup_id() != self._return_id()

    def calculate_one_way_fee(self) -> Decimal:
        """Return ``ONE_WAY_FEE`` for a one-way rental, otherwise 0."""
        return one_way_fee_for(self._pickup_id(), self._return_id())

    def calculate_cost(self, return_date: date | None = None) -> Decimal:
        """Return base price + late fee + one-way fee."""
        return to_money(
            self.base_price()
            + self.calculate_late_fee(return_date)
            + self.calculate_one_way_fee()
        )

    def close_rental(self, return_date: date, return_garage: Garage) -> None:
        """Close the rental: record the return garage, date and final cost.

        Raises RentalAlreadyClosedError if the car was already returned, and
        InvalidDateError if ``return_date`` is before ``start_date``.
        """
        if not self.is_active():
            raise RentalAlreadyClosedError(self.id)
        if return_date < self.start_date:
            raise InvalidDateError(
                f"Return date {return_date} is before the start date "
                f"{self.start_date}"
            )
        self.return_garage = return_garage
        self.return_garage_id = return_garage.id
        self.actual_return_date = return_date
        self.total_cost = self.calculate_cost(return_date)

    def is_active(self) -> bool:
        """Return True while the car has not been returned."""
        return self.actual_return_date is None

    def to_dict(self) -> dict:
        """Return the rental and its price breakdown as a dictionary."""
        return {
            "id": self.id,
            "car_id": self.car_id,
            "car_plate": self.car.plate_number,
            "car_label": f"{self.car.brand} {self.car.model}",
            "customer_id": self.customer_id,
            "customer_name": self.customer.full_name,
            "start_date": self.start_date,
            "expected_return_date": self.expected_return_date,
            "actual_return_date": self.actual_return_date,
            "pickup_garage_id": self._pickup_id(),
            "pickup_garage_name": self.pickup_garage.name,
            "return_garage_id": self._return_id(),
            "return_garage_name": self.return_garage.name,
            "is_active": self.is_active(),
            "is_one_way": self.is_one_way(),
            "base_price": self.base_price(),
            "late_fee": self.calculate_late_fee(),
            "one_way_fee": self.calculate_one_way_fee(),
            "total_cost": self.total_cost,
        }

    def __str__(self) -> str:
        """Return a one-line summary of the rental."""
        state = "active" if self.is_active() else f"closed, {self.total_cost}"
        return (
            f"Rental #{self.id}: {self.car.plate_number} for "
            f"{self.customer.full_name}, {self.start_date} -> "
            f"{self.expected_return_date}, {self.pickup_garage.name} -> "
            f"{self.return_garage.name} ({state})"
        )

    # The relationship objects are set before the row is flushed, when the
    # *_id columns are still empty, so prefer the related garage's id.
    def _pickup_id(self) -> int | None:
        """Return the pickup garage id, from the relationship if loaded."""
        if self.pickup_garage is not None:
            return self.pickup_garage.id
        return self.pickup_garage_id

    def _return_id(self) -> int | None:
        """Return the return garage id, from the relationship if loaded."""
        if self.return_garage is not None:
            return self.return_garage.id
        return self.return_garage_id
