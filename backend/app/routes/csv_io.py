"""Routes to download data as CSV and to upload CSV files."""

import io
from typing import Literal

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import Response

from app.routes import get_agency
from app.schemas.common import ImportResult
from app.services.rental_agency import RentalAgency

router = APIRouter(tags=["csv"])


@router.get("/export/{kind}")
def export_csv(
    kind: Literal["fleet", "rentals", "garages", "customers"],
    agency: RentalAgency = Depends(get_agency),
):
    """Download ``fleet``, ``rentals``, ``garages`` or ``customers`` as CSV."""
    buffer = io.StringIO(newline="")
    agency.export_to_csv(kind, buffer)
    return Response(
        content=buffer.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{kind}.csv"'},
    )


@router.post("/import/{kind}", response_model=ImportResult)
async def import_csv(
    kind: Literal["fleet", "garages", "customers"],
    file: UploadFile = File(...),
    agency: RentalAgency = Depends(get_agency),
):
    """Upload a CSV; returns how many rows were imported and which failed."""
    raw = await file.read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("The file is not UTF-8 encoded text") from None
    return agency.import_from_csv(kind, io.StringIO(text, newline=""))
