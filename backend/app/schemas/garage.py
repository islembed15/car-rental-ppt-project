"""Request and response schemas for garages."""

from pydantic import BaseModel, Field

from app.schemas.common import Money


class GarageCreate(BaseModel):
    """Data needed to create a garage."""

    name: str = Field(min_length=1, max_length=100)
    location: str = Field(min_length=1, max_length=200)
    state: str = Field(min_length=1, max_length=100)
    capacity: int = Field(gt=0)


class GarageOut(GarageCreate):
    """A garage as returned by the API, with its current occupancy."""

    id: int
    cars_stored: int
    has_space: bool


class ReturnOption(GarageOut):
    """A garage offered when returning a car, with flags from the backend."""

    can_accept: bool
    is_planned: bool
    one_way_fee: Money
