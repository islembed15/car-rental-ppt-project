"""Load demo data so the app looks like a real, running agency.

Run from the ``backend`` folder:  ``python seed_demo.py``

1. If the database is empty, the sample CSVs in ``data/`` are imported
   (garages first, then cars, then customers).
2. Two extra customers are registered.
3. About six weeks of rental history is created: closed rentals (revenue,
   one-way trips, late returns) and a few rentals that are still active,
   one of them overdue.

The normal booking rule forbids rentals that start in the past, so the
history rentals are created directly. Every closed rental is then returned
through ``RentalAgency.return_car``, so prices, late fees, one-way fees,
garage capacity and car moves all follow the real business rules.
The script refuses to run twice: it stops if rentals already exist.
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from sqlalchemy import select

from app.database import SessionLocal
from app.models.car import Car
from app.models.customer import Customer
from app.models.rental import Rental
from app.services.rental_agency import RentalAgency

DATA = Path(__file__).resolve().parent / "data"

EXTRA_CUSTOMERS = [
    ("Max Becker", "max.becker@example.com", "+49 221 55506789", "K316R2S3T56"),
    ("Mia Hoffmann", "mia.hoffmann@example.com", "+49 711 55507890", "S529U4V5W57"),
]

# (customer email, plate, started N days ago, planned days, days late,
#  return garage). Listed in date order; each car is back before it is
#  rented again, and every return garage has space at that moment.
CLOSED_RENTALS = [
    ("anna.schmidt@example.com", "B-CR 101", 42, 3, 0, "Berlin Mitte"),
    ("lukas.mueller@example.com", "M-CR 201", 40, 4, 0, "München Zentrum"),
    ("sophie.weber@example.com", "HH-CR 201", 38, 5, 0, "Berlin Mitte"),
    ("jonas.fischer@example.com", "F-CR 101", 35, 2, 0, "Frankfurt Flughafen"),
    ("lea.wagner@example.com", "B-CR 301", 33, 2, 0, "München Zentrum"),
    ("max.becker@example.com", "B-CR 202", 30, 7, 1, "Berlin Mitte"),
    ("anna.schmidt@example.com", "HH-CR 301", 27, 3, 0, "Hamburg Hafen"),
    ("lukas.mueller@example.com", "M-CR 101", 25, 8, 0, "Hamburg Hafen"),
    ("sophie.weber@example.com", "B-CR 102", 21, 3, 0, "Berlin Mitte"),
    ("jonas.fischer@example.com", "HH-CR 201", 18, 4, 2, "Hamburg Hafen"),
    ("lea.wagner@example.com", "M-CR 301", 15, 3, 0, "München Zentrum"),
    ("max.becker@example.com", "F-CR 101", 12, 5, 0, "Frankfurt Flughafen"),
    ("mia.hoffmann@example.com", "B-CR 101", 10, 4, 0, "Berlin Mitte"),
    ("anna.schmidt@example.com", "B-CR 301", 8, 2, 0, "Berlin Mitte"),
    ("lukas.mueller@example.com", "HH-CR 101", 6, 3, 0, "Hamburg Hafen"),
]

# (customer email, plate, started N days ago, planned days, planned return
#  garage). These cars are out right now; the last one is overdue.
ACTIVE_RENTALS = [
    ("jonas.fischer@example.com", "B-CR 201", 3, 5, "Hamburg Hafen"),
    ("mia.hoffmann@example.com", "M-CR 201", 2, 5, "München Zentrum"),
    ("max.becker@example.com", "HH-CR 301", 1, 5, "Berlin Mitte"),
    ("sophie.weber@example.com", "B-CR 202", 6, 5, "Berlin Mitte"),
]


def open_rental(
    agency: RentalAgency, email: str, plate: str, start: date, days: int, ret: str
) -> Rental:
    """Create a rental that may start in the past (history only)."""
    session = agency.session
    customer = session.scalar(select(Customer).where(Customer.email == email))
    car = session.scalar(select(Car).where(Car.plate_number == plate))
    return_garage = next(g for g in agency.list_garages() if g.name == ret)
    with session.no_autoflush:
        rental = Rental(
            car=car,
            pickup_garage=car.garage,  # picked up where the car is stored
            return_garage=return_garage,
            start_date=start,
            expected_return_date=start + timedelta(days=days),
        )
        customer.add_rental(rental)
    session.add(rental)
    car.mark_rented()
    session.commit()
    return rental


def main() -> None:
    """Import the sample data if needed, then create the rental history."""
    today = date.today()
    with SessionLocal() as session:
        agency = RentalAgency(session)
        if agency.list_rentals():
            print("Rentals already exist; demo history not added again.")
            return

        if not agency.list_garages():
            for kind, file in [
                ("garages", "garages.csv"),
                ("fleet", "cars.csv"),
                ("customers", "customers.csv"),
            ]:
                result = agency.import_from_csv(kind, DATA / file)
                print(f"Imported {result['imported']} {kind}")

        known = {customer.email for customer in agency.list_customers()}
        for name, email, phone, licence in EXTRA_CUSTOMERS:
            if email not in known:
                agency.register_customer(name, email, phone, licence)

        for email, plate, ago, days, late, ret in CLOSED_RENTALS:
            start = today - timedelta(days=ago)
            rental = open_rental(agency, email, plate, start, days, ret)
            returned = rental.expected_return_date + timedelta(days=late)
            agency.return_car(rental.id, returned)

        for email, plate, ago, days, ret in ACTIVE_RENTALS:
            open_rental(agency, email, plate, today - timedelta(days=ago), days, ret)

        report = agency.generate_report()
        print(f"Closed rentals: {len(CLOSED_RENTALS)}")
        print(f"Active rentals: {report['active_rentals_count']}")
        print(f"Total revenue:  {report['total_revenue']} €")
        print(f"One-way trips:  {report['one_way_rentals_count']}")


if __name__ == "__main__":
    main()
