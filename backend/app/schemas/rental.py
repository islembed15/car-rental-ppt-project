"""Request and response schemas for rentals, returns and price quotes."""

from datetime import date

from pydantic import BaseModel

from app.schemas.common import Money


class RentalCreate(BaseModel):
    """Data needed to rent a car (return garage may differ from pickup)."""

    customer_id: int
    car_id: int
    pickup_garage_id: int
    return_garage_id: int
    start_date: date
    expected_return_date: date


class RentalReturn(BaseModel):
    """Data sent when the car comes back.

    If ``return_garage_id`` is None, the garage chosen when renting is used.
    """

    return_date: date
    return_garage_id: int | None = None


class RentalOut(BaseModel):
    """A rental with its garages and full price breakdown."""

    id: int
    car_id: int
    car_plate: str
    car_label: str
    customer_id: int
    customer_name: str
    start_date: date
    expected_return_date: date
    actual_return_date: date | None
    pickup_garage_id: int
    pickup_garage_name: str
    return_garage_id: int
    return_garage_name: str
    is_active: bool
    is_one_way: bool
    base_price: Money
    late_fee: Money
    one_way_fee: Money
    total_cost: Money | None


class PriceQuote(BaseModel):
    """Price preview calculated by Python before a rental is confirmed."""

    days: int
    base_price: Money
    one_way_fee: Money
    total: Money
