"""Route for the agency report."""

from fastapi import APIRouter, Depends

from app.routes import get_agency
from app.schemas.common import ReportOut
from app.services.rental_agency import RentalAgency

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("", response_model=ReportOut)
def report(agency: RentalAgency = Depends(get_agency)):
    """Return revenue, rental and garage statistics."""
    return agency.generate_report()
