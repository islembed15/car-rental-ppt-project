"""FastAPI routers. Each route is thin: it calls one RentalAgency method."""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.database import get_session
from app.services.rental_agency import RentalAgency


def get_agency(session: Session = Depends(get_session)) -> RentalAgency:
    """FastAPI dependency giving each request its own RentalAgency."""
    return RentalAgency(session)
