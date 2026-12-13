"""CSV export and import using only the standard ``csv`` module.

Export functions write model objects to a CSV file. Import functions read a
CSV file, check the header, validate every row and return two lists:

* ``valid``: clean dictionaries with converted types, ready to be saved
  (each also has a ``row`` key with its line number);
* ``rejected``: ``{"row": <line number>, "reason": <text>}`` for every bad row.

A bad row never stops the import; it is recorded and the next row is read.
Every function accepts either a file path or an already-open text stream
(the API uses in-memory streams for uploads and downloads).
"""

from __future__ import annotations

import csv
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import IO, Union

from app.models.car import CAR_TYPES, Car
from app.models.customer import Customer
from app.models.garage import Garage
from app.models.rental import Rental

Source = Union[str, Path, IO[str]]

FLEET_COLUMNS = [
    "plate_number",
    "car_type",
    "brand",
    "model",
    "year",
    "daily_rate",
    "status",
    "garage_name",
]
# "status" is exported for information but not required on import: every
# imported car starts as available.
FLEET_REQUIRED = [col for col in FLEET_COLUMNS if col != "status"]

RENTAL_COLUMNS = [
    "id",
    "customer",
    "plate",
    "start_date",
    "expected_return_date",
    "actual_return_date",
    "pickup_garage",
    "return_garage",
    "one_way",
    "total_cost",
]

GARAGE_COLUMNS = ["name", "location", "state", "capacity", "cars_stored"]
GARAGE_REQUIRED = ["name", "location", "state", "capacity"]

CUSTOMER_COLUMNS = ["full_name", "email", "phone", "licence_number"]

MIN_CAR_YEAR = 1950


@contextmanager
def _open(source: Source, mode: str) -> Iterator[IO[str]]:
    """Open a path with the right CSV settings, or pass an open stream through.

    ``newline=""`` lets the csv module handle line endings itself, which
    avoids blank lines between rows on Windows.
    """
    if isinstance(source, (str, Path)):
        # utf-8-sig also accepts files saved by Excel, which start with a BOM.
        encoding = "utf-8-sig" if mode == "r" else "utf-8"
        try:
            handle = open(source, mode, newline="", encoding=encoding)
        except FileNotFoundError:
            raise FileNotFoundError(f"CSV file not found: {source}") from None
        with handle:
            yield handle
    else:
        yield source


def _write(destination: Source, columns: list[str], rows: Iterable[dict]) -> int:
    """Write ``rows`` under a header of ``columns``; return the row count."""
    count = 0
    with _open(destination, "w") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
            count += 1
    return count


def _read(
    source: Source, required: list[str], validate: Callable[[dict], dict]
) -> tuple[list[dict], list[dict]]:
    """Read a CSV, check its header and validate each row with ``validate``.

    Raises ValueError if required columns are missing from the header.
    ``validate`` returns a clean dict or raises ValueError with the reason.
    """
    valid: list[dict] = []
    rejected: list[dict] = []
    with _open(source, "r") as handle:
        reader = csv.DictReader(handle)
        header = [name.strip() for name in (reader.fieldnames or [])]
        missing = [col for col in required if col not in header]
        if missing:
            raise ValueError(f"Missing column(s) in CSV header: {', '.join(missing)}")
        reader.fieldnames = header
        # Line 1 is the header, so the first data row is line 2.
        for row_number, row in enumerate(reader, start=2):
            cleaned = {key: (value or "").strip() for key, value in row.items() if key}
            try:
                item = validate(cleaned)
            except ValueError as error:
                rejected.append({"row": row_number, "reason": str(error)})
            else:
                # Keep the line number so later errors (e.g. a duplicate
                # plate found in the database) can still point at the row.
                item["row"] = row_number
                valid.append(item)
    return valid, rejected


def _required_text(row: dict, column: str) -> str:
    """Return the text in ``column`` or raise ValueError if it is empty."""
    value = row.get(column, "")
    if not value:
        raise ValueError(f"{column} is empty")
    return value


def _positive_int(row: dict, column: str) -> int:
    """Return ``column`` as a positive integer or raise ValueError."""
    raw = row.get(column, "")
    try:
        value = int(raw)
    except ValueError:
        raise ValueError(f"{column} '{raw}' is not a whole number") from None
    if value <= 0:
        raise ValueError(f"{column} must be greater than 0, got {value}")
    return value


# ---------------------------------------------------------------- export


def export_fleet(cars: Iterable[Car], path: Source) -> int:
    """Write the fleet to CSV; return the number of cars written."""
    rows = (
        {
            "plate_number": car.plate_number,
            "car_type": car.car_type,
            "brand": car.brand,
            "model": car.model,
            "year": car.year,
            "daily_rate": f"{car.daily_rate:.2f}",
            "status": car.status,
            "garage_name": car.garage.name,
        }
        for car in cars
    )
    return _write(path, FLEET_COLUMNS, rows)


def export_rentals(rentals: Iterable[Rental], path: Source) -> int:
    """Write rentals (with garages and one-way flag) to CSV; return the count."""
    rows = (
        {
            "id": rental.id,
            "customer": rental.customer.full_name,
            "plate": rental.car.plate_number,
            "start_date": rental.start_date.isoformat(),
            "expected_return_date": rental.expected_return_date.isoformat(),
            "actual_return_date": (
                rental.actual_return_date.isoformat()
                if rental.actual_return_date
                else ""
            ),
            "pickup_garage": rental.pickup_garage.name,
            "return_garage": rental.return_garage.name,
            "one_way": "yes" if rental.is_one_way() else "no",
            "total_cost": (
                f"{rental.total_cost:.2f}" if rental.total_cost is not None else ""
            ),
        }
        for rental in rentals
    )
    return _write(path, RENTAL_COLUMNS, rows)


def export_garages(garages: Iterable[Garage], path: Source) -> int:
    """Write garages with their current car count to CSV; return the count."""
    rows = (
        {
            "name": garage.name,
            "location": garage.location,
            "state": garage.state,
            "capacity": garage.capacity,
            "cars_stored": garage.car_count(),
        }
        for garage in garages
    )
    return _write(path, GARAGE_COLUMNS, rows)


def export_customers(customers: Iterable[Customer], path: Source) -> int:
    """Write customers to CSV; return the number written."""
    rows = (
        {column: getattr(customer, column) for column in CUSTOMER_COLUMNS}
        for customer in customers
    )
    return _write(path, CUSTOMER_COLUMNS, rows)


# ---------------------------------------------------------------- import


def import_garages(path: Source) -> tuple[list[dict], list[dict]]:
    """Read garages from CSV; return ``(valid_rows, rejected_rows)``."""

    def validate(row: dict) -> dict:
        """Check one garage row and convert capacity to int."""
        return {
            "name": _required_text(row, "name"),
            "location": _required_text(row, "location"),
            "state": _required_text(row, "state"),
            "capacity": _positive_int(row, "capacity"),
        }

    return _read(path, GARAGE_REQUIRED, validate)


def import_fleet(
    path: Source, garage_names: set[str] | None = None
) -> tuple[list[dict], list[dict]]:
    """Read cars from CSV; return ``(valid_rows, rejected_rows)``.

    If ``garage_names`` is given, a row whose ``garage_name`` is not in it is
    rejected. This is why garages must be imported before cars.
    """
    max_year = date.today().year + 1

    def validate(row: dict) -> dict:
        """Check one car row and convert year and daily_rate."""
        car_type = _required_text(row, "car_type").lower()
        if car_type not in CAR_TYPES:
            raise ValueError(
                f"unknown car_type '{car_type}' "
                f"(expected one of: {', '.join(CAR_TYPES)})"
            )
        year_text = row.get("year", "")
        try:
            year = int(year_text)
        except ValueError:
            raise ValueError(f"year '{year_text}' is not a whole number") from None
        if not MIN_CAR_YEAR <= year <= max_year:
            raise ValueError(f"year {year} is outside {MIN_CAR_YEAR}-{max_year}")
        rate_text = row.get("daily_rate", "")
        try:
            daily_rate = Decimal(rate_text)
        except InvalidOperation:
            raise ValueError(f"daily_rate '{rate_text}' is not a number") from None
        if daily_rate <= 0:
            raise ValueError("daily_rate must be greater than 0")
        garage_name = _required_text(row, "garage_name")
        if garage_names is not None and garage_name not in garage_names:
            raise ValueError(f"garage '{garage_name}' does not exist")
        return {
            "plate_number": _required_text(row, "plate_number"),
            "car_type": car_type,
            "brand": _required_text(row, "brand"),
            "model": _required_text(row, "model"),
            "year": year,
            "daily_rate": daily_rate,
            "garage_name": garage_name,
        }

    return _read(path, FLEET_REQUIRED, validate)


def import_customers(path: Source) -> tuple[list[dict], list[dict]]:
    """Read customers from CSV; return ``(valid_rows, rejected_rows)``."""

    def validate(row: dict) -> dict:
        """Check one customer row."""
        email = _required_text(row, "email")
        if "@" not in email:
            raise ValueError(f"email '{email}' is not valid")
        return {
            "full_name": _required_text(row, "full_name"),
            "email": email,
            "phone": _required_text(row, "phone"),
            "licence_number": _required_text(row, "licence_number"),
        }

    return _read(path, CUSTOMER_COLUMNS, validate)
