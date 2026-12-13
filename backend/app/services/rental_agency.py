"""The RentalAgency service: every business rule of the agency in one place.

Both interfaces (the CLI in ``cli.py`` and the FastAPI routes) call this class,
so the rules are written once. Methods raise custom exceptions from
``app.exceptions`` instead of returning error codes.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import storage_csv
from app.exceptions import (
    CarNotAvailableError,
    GarageFullError,
    InvalidDateError,
    NotFoundError,
    RentalAlreadyClosedError,
    RentalError,
    WrongGarageError,
)
from app.models.car import CAR_TYPES, STATUS_AVAILABLE, Car, to_money
from app.models.customer import Customer
from app.models.garage import Garage
from app.models.rental import Rental, one_way_fee_for, planned_days

MIN_CAR_YEAR = storage_csv.MIN_CAR_YEAR
CSV_KINDS = ("garages", "fleet", "customers", "rentals")


class RentalAgency:
    """Service object that manages garages, cars, customers and rentals."""

    def __init__(self, session: Session) -> None:
        """Keep the database session used by every method."""
        self.session = session

    # ------------------------------------------------------------ helpers

    @contextmanager
    def _transaction(self) -> Iterator[None]:
        """Commit the changes made in the block, or roll all of them back.

        This keeps the database consistent: for example a car can never be
        "half returned" (rental closed but car not moved) if a step fails.
        """
        try:
            yield
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise

    def _get(self, model: type, entity_id: int, label: str):
        """Load a row by primary key or raise NotFoundError."""
        obj = self.session.get(model, entity_id)
        if obj is None:
            raise NotFoundError(label, entity_id)
        return obj

    def get_garage(self, garage_id: int) -> Garage:
        """Return the garage with this id or raise NotFoundError."""
        return self._get(Garage, garage_id, "Garage")

    def get_car(self, car_id: int) -> Car:
        """Return the car with this id or raise NotFoundError."""
        return self._get(Car, car_id, "Car")

    def get_customer(self, customer_id: int) -> Customer:
        """Return the customer with this id or raise NotFoundError."""
        return self._get(Customer, customer_id, "Customer")

    def get_rental(self, rental_id: int) -> Rental:
        """Return the rental with this id or raise NotFoundError."""
        return self._get(Rental, rental_id, "Rental")

    # ------------------------------------------------------------ listings

    def list_garages(self) -> list[Garage]:
        """Return every garage ordered by name."""
        return list(self.session.scalars(select(Garage).order_by(Garage.name)))

    def list_garages_with_space(self) -> list[Garage]:
        """Return the garages that can still receive a car."""
        return [garage for garage in self.list_garages() if garage.has_space()]

    def list_cars(self) -> list[Car]:
        """Return the whole fleet ordered by id."""
        return list(self.session.scalars(select(Car).order_by(Car.id)))

    def list_garage_cars(
        self, garage_id: int, available_only: bool = False
    ) -> list[Car]:
        """Return the cars stored in a garage (optionally only available ones)."""
        garage = self.get_garage(garage_id)
        if available_only:
            return garage.get_available_cars()
        return list(garage.cars)

    def list_customers(self) -> list[Customer]:
        """Return every customer ordered by name."""
        return list(self.session.scalars(select(Customer).order_by(Customer.full_name)))

    def list_rentals(self, active: bool | None = None) -> list[Rental]:
        """Return rentals, newest first; filter on active/closed if asked."""
        query = select(Rental).order_by(Rental.id.desc())
        if active is True:
            query = query.where(Rental.actual_return_date.is_(None))
        elif active is False:
            query = query.where(Rental.actual_return_date.is_not(None))
        return list(self.session.scalars(query))

    # ------------------------------------------------------------ creation

    def add_garage(self, name: str, location: str, state: str, capacity: int) -> Garage:
        """Create a garage. Raise ValueError on bad or duplicate data."""
        name, location, state = name.strip(), location.strip(), state.strip()
        if not name:
            raise ValueError("Garage name cannot be empty")
        if not location:
            raise ValueError("Garage location cannot be empty")
        if not state:
            raise ValueError("Garage state cannot be empty")
        if capacity <= 0:
            raise ValueError("Garage capacity must be greater than 0")
        duplicate = self.session.scalar(
            select(Garage).where(func.lower(Garage.name) == name.lower())
        )
        if duplicate is not None:
            raise ValueError(f"A garage named '{name}' already exists")
        garage = Garage(name=name, location=location, state=state, capacity=capacity)
        with self._transaction():
            self.session.add(garage)
        return garage

    def add_car(
        self,
        car_type: str,
        plate: str,
        brand: str,
        model: str,
        year: int,
        daily_rate: Decimal | float | str,
        garage_id: int,
    ) -> Car:
        """Create a car of the right subclass and store it in a garage.

        Raises ValueError (bad data, unknown type, duplicate plate),
        NotFoundError (unknown garage) or GarageFullError.
        """
        car_class = CAR_TYPES.get(car_type.strip().lower())
        if car_class is None:
            raise ValueError(
                f"Unknown car type '{car_type}' "
                f"(expected one of: {', '.join(CAR_TYPES)})"
            )
        plate, brand, model = plate.strip().upper(), brand.strip(), model.strip()
        if not plate or not brand or not model:
            raise ValueError("Plate, brand and model are required")
        max_year = date.today().year + 1
        if not MIN_CAR_YEAR <= year <= max_year:
            raise ValueError(f"Year must be between {MIN_CAR_YEAR} and {max_year}")
        try:
            rate = Decimal(str(daily_rate))
        except InvalidOperation:
            raise ValueError(f"Daily rate '{daily_rate}' is not a number") from None
        if rate <= 0:
            raise ValueError("Daily rate must be greater than 0")
        if self.session.scalar(select(Car).where(Car.plate_number == plate)):
            raise ValueError(f"A car with plate {plate} already exists")

        garage = self.get_garage(garage_id)
        if not garage.has_space():
            raise GarageFullError(garage.name, garage.capacity)
        car = car_class(
            plate_number=plate,
            brand=brand,
            model=model,
            year=year,
            daily_rate=to_money(rate),
            status=STATUS_AVAILABLE,
            garage=garage,
        )
        with self._transaction():
            self.session.add(car)
        return car

    def register_customer(
        self, full_name: str, email: str, phone: str, licence_number: str
    ) -> Customer:
        """Create a customer. Raise ValueError on bad or duplicate data."""
        full_name, phone = full_name.strip(), phone.strip()
        email, licence_number = email.strip().lower(), licence_number.strip().upper()
        if not full_name or not phone or not licence_number:
            raise ValueError("Name, phone and licence number are required")
        if "@" not in email or "." not in email.split("@")[-1]:
            raise ValueError(f"Email '{email}' is not valid")
        if self.session.scalar(select(Customer).where(Customer.email == email)):
            raise ValueError(f"A customer with email {email} already exists")
        if self.session.scalar(
            select(Customer).where(Customer.licence_number == licence_number)
        ):
            raise ValueError(
                f"A customer with licence number {licence_number} already exists"
            )
        customer = Customer(
            full_name=full_name, email=email, phone=phone, licence_number=licence_number
        )
        with self._transaction():
            self.session.add(customer)
        return customer

    # ------------------------------------------------------------ renting

    @staticmethod
    def _check_dates(start_date: date, expected_return_date: date) -> None:
        """Raise InvalidDateError if the start is past or the end is before it."""
        if start_date < date.today():
            raise InvalidDateError(f"Start date {start_date} is in the past")
        if expected_return_date < start_date:
            raise InvalidDateError(
                f"Return date {expected_return_date} is before the start date "
                f"{start_date}"
            )

    def _check_pickup(self, car: Car, pickup_garage: Garage) -> None:
        """Raise WrongGarageError if the car is not stored at the pickup garage."""
        if car.garage_id != pickup_garage.id:
            raise WrongGarageError(
                car.plate_number, pickup_garage.name, car.garage.name
            )

    def quote_rental(
        self,
        car_id: int,
        pickup_garage_id: int,
        return_garage_id: int,
        start_date: date,
        end_date: date,
    ) -> dict:
        """Return a price preview: base price, one-way fee and total.

        Uses the same pricing functions as a real rental, so the preview and
        the final bill cannot disagree.
        """
        car = self.get_car(car_id)
        pickup = self.get_garage(pickup_garage_id)
        self.get_garage(return_garage_id)
        self._check_pickup(car, pickup)
        self._check_dates(start_date, end_date)
        days = planned_days(start_date, end_date)
        base = car.calculate_price(days)
        one_way_fee = one_way_fee_for(pickup_garage_id, return_garage_id)
        return {
            "days": days,
            "base_price": base,
            "one_way_fee": one_way_fee,
            "total": to_money(base + one_way_fee),
        }

    def rent_car(
        self,
        customer_id: int,
        car_id: int,
        pickup_garage_id: int,
        return_garage_id: int,
        start_date: date,
        expected_return_date: date,
    ) -> Rental:
        """Rent a car from the garage it is stored in to any return garage.

        Raises NotFoundError, CarNotAvailableError, WrongGarageError or
        InvalidDateError. The return garage's capacity is *not* checked here:
        free space can change before the car comes back, so it is checked in
        :meth:`return_car`.
        """
        customer = self.get_customer(customer_id)
        car = self.get_car(car_id)
        pickup_garage = self.get_garage(pickup_garage_id)
        return_garage = self.get_garage(return_garage_id)
        if not car.is_available():
            raise CarNotAvailableError(
                f"Car {car.plate_number} is not available (status: {car.status})"
            )
        self._check_pickup(car, pickup_garage)
        self._check_dates(start_date, expected_return_date)

        with self._transaction():
            # no_autoflush: loading customer.rentals must not try to save the
            # half-built rental before all its fields are set.
            with self.session.no_autoflush:
                rental = Rental(
                    car=car,
                    pickup_garage=pickup_garage,
                    return_garage=return_garage,
                    start_date=start_date,
                    expected_return_date=expected_return_date,
                )
                customer.add_rental(rental)
            self.session.add(rental)
            car.mark_rented()
        return rental

    def return_car(
        self,
        rental_id: int,
        return_date: date,
        return_garage_id: int | None = None,
    ) -> Rental:
        """Close a rental and move the car to the garage it was returned to.

        If ``return_garage_id`` is None the garage chosen when renting is used;
        otherwise the client changed their mind and that garage is used.
        Raises NotFoundError, RentalAlreadyClosedError, InvalidDateError or
        GarageFullError. On any error nothing is saved: the rental stays
        active and the car stays rented.
        """
        rental = self.get_rental(rental_id)
        if not rental.is_active():
            raise RentalAlreadyClosedError(rental.id)
        if return_garage_id is None:
            return_garage = rental.return_garage
        else:
            return_garage = self.get_garage(return_garage_id)
        car = rental.car

        with self._transaction():
            # Checked at return time, not rental time: free space can change
            # while the car is out.
            if not self.can_accept_return(rental, return_garage):
                raise GarageFullError(return_garage.name, return_garage.capacity)
            rental.close_rental(return_date, return_garage)
            car.move_to_garage(return_garage)
            car.mark_available()
        return rental

    def can_accept_return(self, rental: Rental, garage: Garage) -> bool:
        """Return True if ``garage`` can take back the car of ``rental``.

        The garage the car is still registered in always can (the car kept
        its space while rented); any other garage needs a free space.
        """
        return garage is rental.car.garage or garage.has_space()

    def return_options(self, rental_id: int) -> list[dict]:
        """List every garage with a flag saying if it can take the car back."""
        rental = self.get_rental(rental_id)
        options = []
        for garage in self.list_garages():
            option = garage.to_dict()
            option["can_accept"] = self.can_accept_return(rental, garage)
            option["is_planned"] = garage.id == rental.return_garage_id
            option["one_way_fee"] = one_way_fee_for(rental.pickup_garage_id, garage.id)
            options.append(option)
        return options

    # ------------------------------------------------------------ search

    def search_available_cars(
        self,
        garage_id: int | None = None,
        state: str | None = None,
        car_type: str | None = None,
        max_rate: Decimal | float | None = None,
    ) -> list[Car]:
        """Return available cars matching every filter that is given."""
        return self.search_cars(garage_id, state, car_type, max_rate, True)

    def search_cars(
        self,
        garage_id: int | None = None,
        state: str | None = None,
        car_type: str | None = None,
        max_rate: Decimal | float | None = None,
        available_only: bool = False,
    ) -> list[Car]:
        """Return cars matching every filter given (all statuses by default)."""
        query = select(Car).join(Car.garage).order_by(Car.daily_rate, Car.id)
        if available_only:
            query = query.where(Car.status == STATUS_AVAILABLE)
        if garage_id is not None:
            query = query.where(Car.garage_id == garage_id)
        if state:
            query = query.where(func.lower(Garage.state) == state.strip().lower())
        if car_type:
            car_type = car_type.strip().lower()
            if car_type not in CAR_TYPES:
                raise ValueError(f"Unknown car type '{car_type}'")
            query = query.where(Car.car_type == car_type)
        if max_rate is not None:
            query = query.where(Car.daily_rate <= Decimal(str(max_rate)))
        return list(self.session.scalars(query))

    # ------------------------------------------------------------ reports

    def generate_report(self) -> dict:
        """Return revenue, rental and garage statistics as a dictionary."""
        rentals = self.list_rentals()
        total_revenue = Decimal("0.00")
        one_way_revenue = Decimal("0.00")
        active_count = 0
        one_way_count = 0
        rentals_per_car: dict[str, int] = {}
        pickups: dict[str, int] = {}
        returns: dict[str, int] = {}

        for rental in rentals:
            label = f"{rental.car.brand} {rental.car.model} ({rental.car.plate_number})"
            rentals_per_car[label] = rentals_per_car.get(label, 0) + 1
            pickup_name = rental.pickup_garage.name
            pickups[pickup_name] = pickups.get(pickup_name, 0) + 1
            if rental.is_active():
                active_count += 1
                continue
            # Only closed rentals have been paid and have a final return garage.
            total_revenue += rental.total_cost or Decimal("0.00")
            return_name = rental.return_garage.name
            returns[return_name] = returns.get(return_name, 0) + 1
            if rental.is_one_way():
                one_way_count += 1
                one_way_revenue += rental.calculate_one_way_fee()

        cars_per_garage = {
            garage.name: garage.car_count() for garage in self.list_garages()
        }
        return {
            "total_revenue": to_money(total_revenue),
            "total_rentals": len(rentals),
            "active_rentals_count": active_count,
            "most_rented_car": _most_common(rentals_per_car),
            "cars_per_garage": cars_per_garage,
            "one_way_rentals_count": one_way_count,
            "one_way_revenue": to_money(one_way_revenue),
            "most_popular_pickup_garage": _most_common(pickups),
            "most_popular_return_garage": _most_common(returns),
        }

    # ------------------------------------------------------------ CSV

    def export_to_csv(self, kind: str, path: storage_csv.Source) -> int:
        """Export ``garages``, ``fleet``, ``customers`` or ``rentals`` to CSV."""
        if kind == "garages":
            return storage_csv.export_garages(self.list_garages(), path)
        if kind == "fleet":
            return storage_csv.export_fleet(self.list_cars(), path)
        if kind == "customers":
            return storage_csv.export_customers(self.list_customers(), path)
        if kind == "rentals":
            return storage_csv.export_rentals(self.list_rentals(), path)
        raise ValueError(f"Unknown export type '{kind}' (expected {CSV_KINDS})")

    def import_from_csv(self, kind: str, path: storage_csv.Source) -> dict:
        """Import ``garages``, ``fleet`` or ``customers`` from a CSV file.

        Returns ``{"imported": <count>, "rejected": [{"row", "reason"}]}``.
        Rows rejected by the CSV checks and rows refused by the business rules
        (duplicates, full garage, ...) are both reported. Raises
        FileNotFoundError or ValueError (missing header columns).
        """
        if kind == "garages":
            rows, rejected = storage_csv.import_garages(path)
            save = self._save_garage_row
        elif kind == "fleet":
            garages = {garage.name: garage for garage in self.list_garages()}
            rows, rejected = storage_csv.import_fleet(path, set(garages))

            def save(row: dict) -> None:
                """Create one car in the garage named in the row."""
                self.add_car(
                    row["car_type"],
                    row["plate_number"],
                    row["brand"],
                    row["model"],
                    row["year"],
                    row["daily_rate"],
                    garages[row["garage_name"]].id,
                )

        elif kind == "customers":
            rows, rejected = storage_csv.import_customers(path)
            save = self._save_customer_row
        else:
            raise ValueError(f"Unknown import type '{kind}'")

        imported = 0
        for row in rows:
            try:
                save(row)
                imported += 1
            except (RentalError, ValueError) as error:
                rejected.append({"row": row["row"], "reason": str(error)})
        rejected.sort(key=lambda item: item["row"])
        return {"imported": imported, "rejected": rejected}

    def _save_garage_row(self, row: dict) -> None:
        """Create one garage from an imported CSV row."""
        self.add_garage(row["name"], row["location"], row["state"], row["capacity"])

    def _save_customer_row(self, row: dict) -> None:
        """Create one customer from an imported CSV row."""
        self.register_customer(
            row["full_name"], row["email"], row["phone"], row["licence_number"]
        )


def _most_common(counts: dict[str, int]) -> str | None:
    """Return the key with the highest count, or None if the dict is empty."""
    best_name = None
    best_count = 0
    for name, count in counts.items():
        if count > best_count:
            best_name, best_count = name, count
    return best_name


def default_export_path(kind: str, folder: str | Path = "exports") -> Path:
    """Return ``exports/<kind>.csv``, creating the folder if needed."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{kind}.csv"
