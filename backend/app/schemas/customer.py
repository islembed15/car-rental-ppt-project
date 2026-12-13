"""Request and response schemas for customers."""

from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import Money


class CustomerCreate(BaseModel):
    """Data needed to register a customer."""

    full_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    phone: str = Field(min_length=1, max_length=30)
    licence_number: str = Field(min_length=1, max_length=50)


class CustomerOut(CustomerCreate):
    """A customer as returned by the API."""

    id: int
    active_rentals: int
    total_spent: Money
