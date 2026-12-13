"""FastAPI application: routers, CORS and exception-to-HTTP mapping.

Run from the ``backend`` folder with ``uvicorn app.main:app --reload`` and
open http://localhost:8000/docs to try every route.
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.exceptions import (
    CarNotAvailableError,
    GarageFullError,
    InvalidDateError,
    NotFoundError,
    RentalAlreadyClosedError,
    RentalError,
    WrongGarageError,
)
from app.routes import cars, csv_io, customers, garages, rentals, reports

app = FastAPI(
    title="QuickRent API",
    description="Multi-garage car rental: pick up at the car's garage, "
    "return at any garage.",
    version="1.0.0",
)

# The Vite dev server runs on another port, so the browser needs CORS.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

for module in (garages, cars, customers, rentals, reports, csv_io):
    app.include_router(module.router)

# 404: the thing does not exist. 409: the request conflicts with the current
# state (car already out, garage full). 400: the request itself is wrong.
STATUS_CODES: dict[type[Exception], int] = {
    NotFoundError: 404,
    CarNotAvailableError: 409,
    GarageFullError: 409,
    RentalAlreadyClosedError: 409,
    WrongGarageError: 400,
    InvalidDateError: 400,
    RentalError: 400,
    ValueError: 400,
    FileNotFoundError: 400,
}


def _error_response(error: Exception, status_code: int) -> JSONResponse:
    """Build the ``{"error": ..., "detail": ...}`` body used by the frontend."""
    return JSONResponse(
        status_code=status_code,
        content={"error": type(error).__name__, "detail": str(error)},
    )


def _register(exception_class: type[Exception], status_code: int) -> None:
    """Register a handler that turns ``exception_class`` into ``status_code``."""

    async def handler(request: Request, error: Exception) -> JSONResponse:
        """Return the error as JSON with the mapped status code."""
        return _error_response(error, status_code)

    app.add_exception_handler(exception_class, handler)


for _exception_class, _status_code in STATUS_CODES.items():
    _register(_exception_class, _status_code)


@app.exception_handler(IntegrityError)
async def integrity_error(request: Request, error: IntegrityError) -> JSONResponse:
    """A unique value (plate, email, ...) was saved twice at the same time."""
    return JSONResponse(
        status_code=409,
        content={
            "error": "IntegrityError",
            "detail": "This record conflicts with existing data (duplicate value).",
        },
    )


@app.get("/", tags=["health"])
def root() -> dict:
    """Simple health check."""
    return {"status": "ok", "docs": "/docs"}
