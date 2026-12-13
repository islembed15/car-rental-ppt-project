"""Request and response schemas for cars."""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import Money

CarType = Literal["economy", "suv", "luxury"]


class CarCreate(BaseModel):
    """Data needed to add a car to a garage."""

    car_type: CarType
    plate_number: str = Field(min_length=1, max_length=20)
    brand: str = Field(min_length=1, max_length=50)
    model: str = Field(min_length=1, max_length=50)
    year: int = Field(ge=1950)
    daily_rate: Money = Field(gt=0)
    garage_id: int


class CarOut(CarCreate):
    """A car as returned by the API, with its status and current garage."""

    id: int
    status: str
    garage_name: str | None
