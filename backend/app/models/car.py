"""The Car model and its subclasses (single-table inheritance).

All car types share one ``cars`` table. The ``car_type`` column tells
SQLAlchemy which Python class to build for each row, and each subclass
overrides :meth:`Car.calculate_price` with its own pricing rule
(polymorphism).
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.exceptions import CarNotAvailableError, GarageFullError

if TYPE_CHECKING:
    from app.models.garage import Garage
    from app.models.rental import Rental

# Car statuses
STATUS_AVAILABLE = "available"
STATUS_RENTED = "rented"
STATUS_MAINTENANCE = "maintenance"
CAR_STATUSES = (STATUS_AVAILABLE, STATUS_RENTED, STATUS_MAINTENANCE)

# Pricing constants for each car type
ECONOMY_LONG_RENTAL_DAYS = 7
ECONOMY_LONG_RENTAL_DISCOUNT = Decimal("0.10")  # 10% off for 7+ days
SUV_DAILY_SURCHARGE = Decimal("15.00")  # extra per day for an SUV
LUXURY_MULTIPLIER = Decimal("1.25")  # luxury cars cost 25% more
LUXURY_MINIMUM_DAYS = 2  # a luxury car is always charged for 2+ days

CENT = Decimal("0.01")
CURRENCY = "€"  # all prices are in euros


def to_money(value: Decimal) -> Decimal:
    """Round a Decimal to 2 decimal places (cents)."""
    return Decimal(value).quantize(CENT)


def format_money(value: Decimal) -> str:
    """Return a price as text with the currency, e.g. ``35.00 €``."""
    return f"{to_money(value)} {CURRENCY}"


class Car(Base):
    """A car of the fleet, stored in one garage at any time."""

    __tablename__ = "cars"

    id: Mapped[int] = mapped_column(primary_key=True)
    plate_number: Mapped[str] = mapped_column(String(20), unique=True)
    brand: Mapped[str] = mapped_column(String(50))
    model: Mapped[str] = mapped_column(String(50))
    year: Mapped[int]
    daily_rate: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    status: Mapped[str] = mapped_column(String(20), default=STATUS_AVAILABLE)
    car_type: Mapped[str] = mapped_column(String(20))
    garage_id: Mapped[int] = mapped_column(ForeignKey("garages.id"))

    garage: Mapped[Garage] = relationship(back_populates="cars")
    rentals: Mapped[list[Rental]] = relationship(back_populates="car")

    __mapper_args__ = {
        "polymorphic_on": "car_type",
        "polymorphic_identity": "car",
    }

    def base_price(self, days: int) -> Decimal:
        """Return ``daily_rate * days``; raise ValueError if days < 1."""
        if days < 1:
            raise ValueError("A rental must last at least 1 day")
        return to_money(Decimal(self.daily_rate) * days)

    def calculate_price(self, days: int) -> Decimal:
        """Return the rental price for ``days`` days (overridden by subclasses)."""
        return self.base_price(days)

    def is_available(self) -> bool:
        """Return True if the car can be rented right now."""
        return self.status == STATUS_AVAILABLE

    def mark_rented(self) -> None:
        """Mark the car as rented; raise CarNotAvailableError if it is not free."""
        if not self.is_available():
            raise CarNotAvailableError(
                f"Car {self.plate_number} cannot be rented: it is {self.status}"
            )
        self.status = STATUS_RENTED

    def mark_available(self) -> None:
        """Make the car available again after a rental or maintenance."""
        if self.is_available():
            raise CarNotAvailableError(f"Car {self.plate_number} is already available")
        self.status = STATUS_AVAILABLE

    def mark_maintenance(self) -> None:
        """Send an available car to maintenance; a rented car cannot go."""
        if self.status == STATUS_RENTED:
            raise CarNotAvailableError(
                f"Car {self.plate_number} is rented and cannot go to maintenance"
            )
        self.status = STATUS_MAINTENANCE

    def move_to_garage(self, garage: Garage) -> None:
        """Store the car in ``garage``; raise GarageFullError if it has no space.

        Moving a car to the garage it is already in changes nothing, because
        the car already occupies one of that garage's spaces.
        """
        if self.garage is garage:
            return
        if not garage.has_space():
            raise GarageFullError(garage.name, garage.capacity)
        self.garage = garage

    def type_label(self) -> str:
        """Return a human-readable name for the car type, e.g. ``SUV``."""
        return "Car"

    def to_dict(self) -> dict:
        """Return the car as a plain dictionary (used by the API and CSV)."""
        return {
            "id": self.id,
            "car_type": self.car_type,
            "plate_number": self.plate_number,
            "brand": self.brand,
            "model": self.model,
            "year": self.year,
            "daily_rate": to_money(self.daily_rate),
            "status": self.status,
            "garage_id": self.garage_id,
            "garage_name": self.garage.name if self.garage else None,
        }

    def __str__(self) -> str:
        """Return e.g. ``[SUV] VW Tiguan 2022 (B-CR 201) 59.00 €/day``."""
        return (
            f"[{self.type_label()}] {self.brand} {self.model} {self.year} "
            f"({self.plate_number}) {format_money(self.daily_rate)}/day - {self.status}"
        )


class EconomyCar(Car):
    """A cheap car: 10% discount for rentals of 7 days or more."""

    __mapper_args__ = {"polymorphic_identity": "economy"}

    def calculate_price(self, days: int) -> Decimal:
        """Return the base price, minus the long-rental discount for 7+ days."""
        price = self.base_price(days)
        if days >= ECONOMY_LONG_RENTAL_DAYS:
            price = price * (1 - ECONOMY_LONG_RENTAL_DISCOUNT)
        return to_money(price)

    def type_label(self) -> str:
        """Return ``Economy``."""
        return "Economy"


class SUV(Car):
    """A sport utility vehicle: a fixed surcharge is added for every day."""

    __mapper_args__ = {"polymorphic_identity": "suv"}

    def calculate_price(self, days: int) -> Decimal:
        """Return the base price plus ``SUV_DAILY_SURCHARGE`` per day."""
        return to_money(self.base_price(days) + SUV_DAILY_SURCHARGE * days)

    def type_label(self) -> str:
        """Return ``SUV``."""
        return "SUV"


class LuxuryCar(Car):
    """A luxury car: 25% more expensive and charged for at least 2 days."""

    __mapper_args__ = {"polymorphic_identity": "luxury"}

    def calculate_price(self, days: int) -> Decimal:
        """Return the base price x 1.25, charging at least 2 days."""
        if days < 1:  # still reject invalid input before applying the minimum
            raise ValueError("A rental must last at least 1 day")
        charged_days = max(days, LUXURY_MINIMUM_DAYS)
        return to_money(self.base_price(charged_days) * LUXURY_MULTIPLIER)

    def type_label(self) -> str:
        """Return ``Luxury``."""
        return "Luxury"


# Maps the ``car_type`` text used in forms and CSV files to the right class.
CAR_TYPES: dict[str, type[Car]] = {
    "economy": EconomyCar,
    "suv": SUV,
    "luxury": LuxuryCar,
}
