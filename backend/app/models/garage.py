"""The Garage model: a branch of the agency where cars are stored."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:  # imported only for type hints, avoiding circular imports
    from app.models.car import Car
    from app.models.rental import Rental


class Garage(Base):
    """A garage (branch) with an address, a state and a maximum capacity.

    Every car is stored in exactly one garage. A rented car keeps its place in
    the garage it was picked up from until it is returned, so that space is
    never given away while the car is out.
    """

    __tablename__ = "garages"
    __table_args__ = (CheckConstraint("capacity > 0", name="ck_garage_capacity"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    location: Mapped[str] = mapped_column(String(200))
    state: Mapped[str] = mapped_column(String(100))
    capacity: Mapped[int]

    cars: Mapped[list[Car]] = relationship(back_populates="garage")
    # Rental has two foreign keys to garages, so each relationship must say
    # which column it follows.
    pickups: Mapped[list[Rental]] = relationship(
        back_populates="pickup_garage", foreign_keys="Rental.pickup_garage_id"
    )
    returns: Mapped[list[Rental]] = relationship(
        back_populates="return_garage", foreign_keys="Rental.return_garage_id"
    )

    def car_count(self) -> int:
        """Return how many cars are currently stored in this garage."""
        return len(self.cars)

    def has_space(self) -> bool:
        """Return True if the garage can store at least one more car."""
        return self.car_count() < self.capacity

    def free_spaces(self) -> int:
        """Return the number of free parking spaces left in the garage."""
        return max(self.capacity - self.car_count(), 0)

    def get_available_cars(self) -> list[Car]:
        """Return the cars stored here that can be rented right now."""
        return [car for car in self.cars if car.is_available()]

    def to_dict(self) -> dict:
        """Return the garage as a plain dictionary (used by the API and CSV)."""
        return {
            "id": self.id,
            "name": self.name,
            "location": self.location,
            "state": self.state,
            "capacity": self.capacity,
            "cars_stored": self.car_count(),
            "has_space": self.has_space(),
        }

    def __str__(self) -> str:
        """Return e.g. ``Downtown Garage, 221 Main Street (New York) 12/20``."""
        return (
            f"{self.name}, {self.location} ({self.state}) "
            f"{self.car_count()}/{self.capacity}"
        )
