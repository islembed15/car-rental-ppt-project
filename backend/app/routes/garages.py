"""Routes for garages and the cars stored in them."""

from fastapi import APIRouter, Depends, status

from app.routes import get_agency
from app.schemas.car import CarOut
from app.schemas.garage import GarageCreate, GarageOut
from app.services.rental_agency import RentalAgency

router = APIRouter(prefix="/garages", tags=["garages"])


@router.get("", response_model=list[GarageOut])
def list_garages(agency: RentalAgency = Depends(get_agency)):
    """List every garage with its occupancy."""
    return [garage.to_dict() for garage in agency.list_garages()]


@router.post("", response_model=GarageOut, status_code=status.HTTP_201_CREATED)
def add_garage(data: GarageCreate, agency: RentalAgency = Depends(get_agency)):
    """Create a garage."""
    garage = agency.add_garage(data.name, data.location, data.state, data.capacity)
    return garage.to_dict()


@router.get("/{garage_id}", response_model=GarageOut)
def get_garage(garage_id: int, agency: RentalAgency = Depends(get_agency)):
    """Return one garage."""
    return agency.get_garage(garage_id).to_dict()


@router.get("/{garage_id}/cars", response_model=list[CarOut])
def garage_cars(
    garage_id: int,
    available: bool = False,
    agency: RentalAgency = Depends(get_agency),
):
    """List the cars stored in a garage (``?available=true`` for free ones)."""
    return [car.to_dict() for car in agency.list_garage_cars(garage_id, available)]
