"""Routes for customers."""

from fastapi import APIRouter, Depends, status

from app.routes import get_agency
from app.schemas.customer import CustomerCreate, CustomerOut
from app.services.rental_agency import RentalAgency

router = APIRouter(prefix="/customers", tags=["customers"])


@router.get("", response_model=list[CustomerOut])
def list_customers(agency: RentalAgency = Depends(get_agency)):
    """List every customer."""
    return [customer.to_dict() for customer in agency.list_customers()]


@router.post("", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
def register_customer(data: CustomerCreate, agency: RentalAgency = Depends(get_agency)):
    """Register a customer."""
    customer = agency.register_customer(
        data.full_name, data.email, data.phone, data.licence_number
    )
    return customer.to_dict()
