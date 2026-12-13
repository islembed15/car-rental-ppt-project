"""Routes for searching and adding cars."""

from decimal import Decimal

from fastapi import APIRouter, Depends, status

from app.routes import get_agency
from app.schemas.car import CarCreate, CarOut, CarType
from app.services.rental_agency import RentalAgency

router = APIRouter(prefix="/cars", tags=["cars"])


@router.get("", response_model=list[CarOut])
def search_cars(
    garage_id: int | None = None,
    state: str | None = None,
    car_type: CarType | None = None,
    max_rate: Decimal | None = None,
    available: bool = True,
    agency: RentalAgency = Depends(get_agency),
):
    """Search cars; only available ones unless ``?available=false``."""
    cars = agency.search_cars(garage_id, state, car_type, max_rate, available)
    return [car.to_dict() for car in cars]


@router.post("", response_model=CarOut, status_code=status.HTTP_201_CREATED)
def add_car(data: CarCreate, agency: RentalAgency = Depends(get_agency)):
    """Add a car to a garage."""
    car = agency.add_car(
        data.car_type,
        data.plate_number,
        data.brand,
        data.model,
        data.year,
        data.daily_rate,
        data.garage_id,
    )
    return car.to_dict()
