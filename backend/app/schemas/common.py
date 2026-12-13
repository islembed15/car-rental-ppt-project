"""Shared schema pieces: money type, error body, import result and report."""

from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, PlainSerializer

# Money is kept as Decimal in Python (exact cents) and sent as a JSON number.
Money = Annotated[
    Decimal, PlainSerializer(lambda value: float(value), return_type=float)
]


class ErrorOut(BaseModel):
    """Body returned for every business error, e.g. a full garage."""

    error: str
    detail: str


class RejectedRow(BaseModel):
    """One CSV row that could not be imported, and why."""

    row: int
    reason: str


class ImportResult(BaseModel):
    """Result of a CSV upload."""

    imported: int
    rejected: list[RejectedRow]


class ReportOut(BaseModel):
    """Statistics returned by ``RentalAgency.generate_report``."""

    total_revenue: Money
    total_rentals: int
    active_rentals_count: int
    most_rented_car: str | None
    cars_per_garage: dict[str, int]
    one_way_rentals_count: int
    one_way_revenue: Money
    most_popular_pickup_garage: str | None
    most_popular_return_garage: str | None
