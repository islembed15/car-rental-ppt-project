"""The Customer model: a registered client of the agency."""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.rental import Rental


class Customer(Base):
    """A client who can rent cars. Email and licence number are unique."""

    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(120), unique=True)
    phone: Mapped[str] = mapped_column(String(30))
    licence_number: Mapped[str] = mapped_column(String(50), unique=True)

    rentals: Mapped[list[Rental]] = relationship(back_populates="customer")

    def add_rental(self, rental: Rental) -> None:
        """Attach a rental to this customer's history."""
        self.rentals.append(rental)

    def get_active_rentals(self) -> list[Rental]:
        """Return the rentals whose car has not been returned yet."""
        return [rental for rental in self.rentals if rental.is_active()]

    def total_spent(self) -> Decimal:
        """Return the total paid for all closed rentals."""
        total = Decimal("0.00")
        for rental in self.rentals:
            if rental.total_cost is not None:
                total += rental.total_cost
        return total

    def to_dict(self) -> dict:
        """Return the customer as a plain dictionary (used by the API and CSV)."""
        return {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "licence_number": self.licence_number,
            "active_rentals": len(self.get_active_rentals()),
            "total_spent": self.total_spent(),
        }

    def __str__(self) -> str:
        """Return e.g. ``#3 Jane Doe <jane@example.com>``."""
        return f"#{self.id} {self.full_name} <{self.email}>"
