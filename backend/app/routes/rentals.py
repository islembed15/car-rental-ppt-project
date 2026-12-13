"""Routes for renting, quoting and returning cars."""

from datetime import date

from fastapi import APIRouter, Depends, status

from app.routes import get_agency
from app.schemas.garage import ReturnOption
from app.schemas.rental import PriceQuote, RentalCreate, RentalOut, RentalReturn
from app.services.rental_agency import RentalAgency

router = APIRouter(prefix="/rentals", tags=["rentals"])


@router.get("", response_model=list[RentalOut])
def list_rentals(
    active: bool | None = None, agency: RentalAgency = Depends(get_agency)
):
    """List rentals; ``?active=true`` for open ones, ``false`` for closed."""
    return [rental.to_dict() for rental in agency.list_rentals(active)]


@router.get("/quote", response_model=PriceQuote)
def quote(
    car_id: int,
    pickup_garage_id: int,
    return_garage_id: int,
    start_date: date,
    end_date: date,
    agency: RentalAgency = Depends(get_agency),
):
    """Preview the price (base + one-way fee) before renting."""
    return agency.quote_rental(
        car_id, pickup_garage_id, return_garage_id, start_date, end_date
    )


@router.post("", response_model=RentalOut, status_code=status.HTTP_201_CREATED)
def rent_car(data: RentalCreate, agency: RentalAgency = Depends(get_agency)):
    """Rent a car from its garage, to be returned at any garage."""
    rental = agency.rent_car(
        data.customer_id,
        data.car_id,
        data.pickup_garage_id,
        data.return_garage_id,
        data.start_date,
        data.expected_return_date,
    )
    return rental.to_dict()


@router.post("/{rental_id}/return", response_model=RentalOut)
def return_car(
    rental_id: int, data: RentalReturn, agency: RentalAgency = Depends(get_agency)
):
    """Return a car, optionally to a different garage than planned."""
    rental = agency.return_car(rental_id, data.return_date, data.return_garage_id)
    return rental.to_dict()


@router.get("/{rental_id}/return-options", response_model=list[ReturnOption])
def return_options(rental_id: int, agency: RentalAgency = Depends(get_agency)):
    """List all garages, flagging which ones can take this car back."""
    return agency.return_options(rental_id)
