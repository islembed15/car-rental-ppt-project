# QuickRent

QuickRent is a car rental agency system built for the B100 *Introduction to Computer Programming with Python* module. Staff manage a fleet spread across several **garages**, register customers, rent and return cars, preview prices, search available cars, import and export CSV files and view revenue reports. Everything works from a **menu-driven CLI** or a **React web UI**; both use the same Python service, which holds all the business rules.

## Features

- All prices are in **euros (€)**. Sample data uses German garages (Bundesländer as states) and German phone numbers.
- Fleet management across several garages. Each garage has a **location** (address), a **state** and a **capacity**.
- **Pick up a car from the garage it is stored in and return it to any garage.** The client chooses the return garage when renting and can change it when returning.
- A flat **one-way fee** when the return garage differs from the pickup garage. The car then belongs to the return garage.
- Pricing per car type (economy, SUV, luxury) through polymorphism.
- Late fees for cars returned after the expected date.
- Search for available cars by garage, state, type or maximum daily rate.
- Reports: revenue, active rentals, most rented car, cars per garage, one-way statistics, most popular pickup and return garages.
- CSV import (garages, cars, customers) with row-level error reports, and CSV export (garages, fleet, customers, rentals).
- Two interfaces: a menu-driven CLI and a web UI (FastAPI + React + shadcn/ui).

## Tech stack

| Layer | Technology |
|-------|------------|
| Database | PostgreSQL |
| ORM and migrations | SQLAlchemy 2.x, Alembic |
| API | FastAPI, Pydantic v2, Uvicorn |
| Web UI | React 19, TypeScript, Vite, Tailwind CSS 4, shadcn/ui |
| CLI | Python standard library (`input`, `csv`) |
| Quality | pytest, flake8, black |

## Installation

Prerequisites: Python 3.12+, Node.js 20+, PostgreSQL 14+.

1. **Database:** create a user and a database:
   ```sql
   CREATE USER car_rental WITH PASSWORD 'choose-a-password';
   CREATE DATABASE car_rental OWNER car_rental;
   ```
2. **Environment file:** copy `.env.example` to `.env` (in the project root) and set your connection string:
   ```
   DATABASE_URL=postgresql+psycopg://car_rental:choose-a-password@localhost:5432/car_rental
   ```
3. **Python environment** (from the project root):
   ```bash
   python -m venv venv
   venv\Scripts\activate          # Windows  (macOS/Linux: source venv/bin/activate)
   pip install -r requirements.txt
   ```
4. **Create the tables:**
   ```bash
   cd backend
   alembic upgrade head
   ```
5. **Frontend dependencies:**
   ```bash
   cd frontend
   npm install
   ```

## How to run

All backend commands are run from the `backend` folder with the virtual environment active.

| What | Command | Then |
|------|---------|------|
| API | `uvicorn app.main:app --reload` | open http://localhost:8000/docs |
| Web UI | `npm run dev` (in `frontend/`) | open http://localhost:5173 |
| CLI | `python cli.py` | follow the menu |
| Tests | `pytest -v` | |
| Lint | `flake8 .` and `black .` | |

To load the sample data, use CLI option **10** (or the *Import / Export* tab) and import **garages first**, then `fleet` (cars), then `customers`.

For a demo that looks like a running agency, run `python seed_demo.py` instead. On an empty database it imports the sample files, then adds six weeks of rental history (revenue, one-way trips, late returns) and four cars that are currently out, one of them overdue. It only runs once; if rentals already exist it does nothing.

## Example usage

### CLI: one-way rental Berlin → München

```
Choose an option: 6
  #1 Anna Schmidt <anna.schmidt@example.com>
  ...
Customer id: 1
Pickup garage:
  #1   Berlin Mitte, Friedrichstraße 120 (Berlin) 5/6  [space]
  #4   Frankfurt Flughafen, Flughafenstraße 12 (Hessen) 1/1  [FULL]
  #3   Hamburg Hafen, Am Sandtorkai 30 (Hamburg) 4/5  [space]
  #2   München Zentrum, Sonnenstraße 15 (Bayern) 3/4  [space]
Pickup garage id: 1
Available cars in this garage:
  #1   [Economy] Volkswagen Golf 2022 (B-CR 101) 39.00 €/day - available  @ Berlin Mitte
  ...
Car id: 1
Return garage id [1]: 2
Start date [2026-12-09]:
Expected return date (YYYY-MM-DD): 2026-12-12

  Days:         3
  Base price:   117.00 €
  One-way fee:  50.00 €
  Total:        167.00 €
Confirm rental? (y/n): y

Choose an option: 7
Rental id: 1
Planned return garage: München Zentrum, Sonnenstraße 15 (Bayern) 3/4
Return to a different garage? (y/n): n
Return date [2026-12-09]: 2026-12-12

------------- RECEIPT -------------
  Rental #1  Anna Schmidt
  Car:          Volkswagen Golf (B-CR 101)
  Route:        Berlin Mitte -> München Zentrum
  Base price:   117.00 €
  Late fee:     0.00 €
  One-way fee:  50.00 €
  TOTAL:        167.00 €
  Car is now at München Zentrum, Sonnenstraße 15 (Bayern) 4/4
-----------------------------------
```

The full session is in [evidence/cli-session.txt](evidence/cli-session.txt).

### API

```http
POST /rentals
{"customer_id": 1, "car_id": 1, "pickup_garage_id": 1, "return_garage_id": 2,
 "start_date": "2026-12-09", "expected_return_date": "2026-12-12"}
→ 201 {"id": 1, "is_one_way": true, "one_way_fee": 50.0, "total_cost": null, ...}

POST /rentals/1/return
{"return_date": "2026-12-12", "return_garage_id": 3}     # client changed their mind
→ 200 {"return_garage_name": "Hamburg Hafen", "one_way_fee": 50.0, "total_cost": 167.0, ...}

POST /rentals/1/return   (to a full garage)
→ 409 {"error": "GarageFullError", "detail": "Garage Frankfurt Flughafen is full (1/1 spaces used)"}
```

| Method and path | Purpose |
|-----------------|---------|
| `GET/POST /garages`, `GET /garages/{id}` | list, add, details |
| `GET /garages/{id}/cars?available=true` | cars stored in a garage |
| `GET /cars?garage_id=&state=&car_type=&max_rate=&available=` · `POST /cars` | search, add |
| `GET/POST /customers` | list, register |
| `GET /rentals?active=` · `POST /rentals` | list, rent |
| `GET /rentals/quote?car_id=&pickup_garage_id=&return_garage_id=&start_date=&end_date=` | price preview |
| `GET /rentals/{id}/return-options` | which garages can take the car back |
| `POST /rentals/{id}/return` | return (optional new `return_garage_id`) |
| `GET /reports` | statistics |
| `GET /export/{fleet,rentals,garages,customers}` · `POST /import/{fleet,garages,customers}` | CSV |

## Business rules

### Garages
1. A car can only be **picked up from the garage it is stored in**; otherwise `WrongGarageError` (HTTP 400), whose message says where the car is.
2. The client chooses **any return garage** when renting, and can change it when returning.
3. Capacity is checked **when the car comes back**, not when it is rented, because free space can change in the meantime. A garage with `car_count() >= capacity` refuses the car (`GarageFullError`, HTTP 409) and the rental stays open.
4. A rented car **keeps its space** in the pickup garage until it is returned, so it can always come back there.
5. If the return garage differs from the pickup garage, a flat **one-way fee of 50.00 €** (`ONE_WAY_FEE`) is added.
6. On return, the car's garage becomes the return garage, so the next client picks it up there.

### Pricing
| Car type | Price for *d* days |
|----------|-------------------|
| Economy | `rate × d`, **10% off** for 7 days or more |
| SUV | `rate × d + 15.00 € × d` (daily surcharge) |
| Luxury | `rate × max(d, 2) × 1.25` (minimum 2 days) |

- *d* is the planned number of days (`expected_return_date − start_date`). A same-day rental counts as 1 day. Returning early does not reduce the price.
- A rental cannot start in the past, and the expected return date cannot be before the start date (`InvalidDateError`, HTTP 400).

### Late fee
Every day after the expected return date costs `daily_rate × 1.5`.

**Total = car price + late fee + one-way fee.** All of these are calculated in Python. The web UI only displays what the API returns, including the price preview (`/rentals/quote`) and which garages can take a car back.

## Project structure

```
backend/
├── app/
│   ├── models/
│   │   ├── garage.py          Garage: location, state, capacity, has_space(), car_count()
│   │   ├── car.py             Car + EconomyCar / SUV / LuxuryCar (single-table inheritance)
│   │   ├── customer.py        Customer: rentals, total_spent()
│   │   └── rental.py          Rental: late fee, one-way fee, close_rental()
│   ├── services/
│   │   └── rental_agency.py   RentalAgency: every business rule, used by CLI and API
│   ├── routes/                FastAPI routers (thin: one service call each)
│   ├── schemas/               Pydantic request/response models
│   ├── exceptions.py          RentalError and its subclasses
│   ├── storage_csv.py         CSV import/export with row-level validation
│   ├── database.py            engine, session factory, Base
│   └── main.py                FastAPI app, CORS, exception → HTTP status mapping
├── alembic/                   database migrations
├── data/                      sample CSVs (garages, cars, customers, cars_bad)
├── tests/                     pytest suite (in-memory SQLite, isolated per test)
└── cli.py                     menu-driven command-line interface
frontend/
└── src/
    ├── api.ts                 the only module that calls the backend
    ├── pages/                 Rentals, Fleet, Garages, Customers, Reports, Import / Export
    └── components/            RentDialog, ReturnDialog and shadcn/ui components
evidence/                      test, lint and CLI output for the report
```

## Error handling

| Exception | When | HTTP |
|-----------|------|------|
| `NotFoundError` | unknown car, customer, garage or rental id | 404 |
| `CarNotAvailableError` | car is rented or in maintenance | 409 |
| `GarageFullError` | garage has no free space | 409 |
| `RentalAlreadyClosedError` | returning a rental twice | 409 |
| `WrongGarageError` | pickup garage is not where the car is | 400 |
| `InvalidDateError` | dates in the wrong order or in the past | 400 |
| `ValueError` / `FileNotFoundError` | bad data, CSV header or missing file | 400 |

All custom exceptions inherit from `RentalError`, so the CLI catches them with one `except RentalError` and keeps running. Pydantic validation errors return 422.

## Class diagram

The full diagrams (every method, the exception hierarchy and the layers) are in [docs/class-diagram.md](docs/class-diagram.md).

```mermaid
classDiagram
    direction LR
    class Garage {
        +int id
        +str name
        +str location
        +str state
        +int capacity
        +car_count() int
        +has_space() bool
        +free_spaces() int
        +get_available_cars() list~Car~
        +to_dict() dict
    }
    class Car {
        +int id
        +str plate_number
        +str brand
        +str model
        +int year
        +Decimal daily_rate
        +str status
        +str car_type
        +int garage_id
        +calculate_price(days) Decimal
        +is_available() bool
        +mark_rented()
        +mark_available()
        +move_to_garage(garage)
        +to_dict() dict
    }
    class EconomyCar { +calculate_price(days) Decimal }
    class SUV { +calculate_price(days) Decimal }
    class LuxuryCar { +calculate_price(days) Decimal }
    class Customer {
        +int id
        +str full_name
        +str email
        +str phone
        +str licence_number
        +add_rental(rental)
        +get_active_rentals() list~Rental~
        +total_spent() Decimal
        +to_dict() dict
    }
    class Rental {
        +int id
        +date start_date
        +date expected_return_date
        +date actual_return_date
        +int pickup_garage_id
        +int return_garage_id
        +Decimal total_cost
        +get_days() int
        +calculate_late_fee(date) Decimal
        +is_one_way() bool
        +calculate_one_way_fee() Decimal
        +calculate_cost() Decimal
        +close_rental(date, garage)
        +is_active() bool
    }
    class RentalAgency {
        +add_garage()
        +add_car()
        +register_customer()
        +rent_car()
        +return_car()
        +quote_rental()
        +search_available_cars()
        +generate_report()
        +export_to_csv()
        +import_from_csv()
    }
    Car <|-- EconomyCar
    Car <|-- SUV
    Car <|-- LuxuryCar
    Garage "1" --> "*" Car : stores
    Garage "1" --> "*" Rental : pickup
    Garage "1" --> "*" Rental : return
    Customer "1" --> "*" Rental
    Car "1" --> "*" Rental
    RentalAgency ..> Garage : uses
    RentalAgency ..> Car : uses
    RentalAgency ..> Customer : uses
    RentalAgency ..> Rental : uses
```
