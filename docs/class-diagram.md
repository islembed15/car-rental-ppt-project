# Class Diagram — QuickRent

The diagrams below are written in [Mermaid](https://mermaid.js.org/). They render automatically on GitHub and in VS Code's Markdown preview (with a Mermaid extension). To get a PNG for the report, paste a diagram into https://mermaid.live and export it.

## 1. Domain model and service

```mermaid
classDiagram
    direction TB

    class Garage {
        +int id
        +str name
        +str location
        +str state
        +int capacity
        +list~Car~ cars
        +list~Rental~ pickups
        +list~Rental~ returns
        +car_count() int
        +has_space() bool
        +free_spaces() int
        +get_available_cars() list~Car~
        +to_dict() dict
        +__str__() str
    }

    class Car {
        <<abstract-like parent>>
        +int id
        +str plate_number
        +str brand
        +str model
        +int year
        +Decimal daily_rate
        +str status
        +str car_type
        +int garage_id
        +base_price(days) Decimal
        +calculate_price(days) Decimal
        +is_available() bool
        +mark_rented()
        +mark_available()
        +mark_maintenance()
        +move_to_garage(garage)
        +type_label() str
        +to_dict() dict
        +__str__() str
    }

    class EconomyCar {
        car_type = "economy"
        +calculate_price(days) Decimal
        +type_label() str
    }

    class SUV {
        car_type = "suv"
        +calculate_price(days) Decimal
        +type_label() str
    }

    class LuxuryCar {
        car_type = "luxury"
        +calculate_price(days) Decimal
        +type_label() str
    }

    class Customer {
        +int id
        +str full_name
        +str email
        +str phone
        +str licence_number
        +list~Rental~ rentals
        +add_rental(rental)
        +get_active_rentals() list~Rental~
        +total_spent() Decimal
        +to_dict() dict
        +__str__() str
    }

    class Rental {
        +int id
        +int car_id
        +int customer_id
        +date start_date
        +date expected_return_date
        +date actual_return_date
        +int pickup_garage_id
        +int return_garage_id
        +Decimal total_cost
        +get_days() int
        +base_price() Decimal
        +days_late(return_date) int
        +calculate_late_fee(return_date) Decimal
        +is_one_way() bool
        +calculate_one_way_fee() Decimal
        +calculate_cost(return_date) Decimal
        +close_rental(return_date, return_garage)
        +is_active() bool
        +to_dict() dict
        +__str__() str
    }

    class RentalAgency {
        <<service>>
        +Session session
        +add_garage(name, location, state, capacity) Garage
        +add_car(car_type, plate, brand, model, year, daily_rate, garage_id) Car
        +register_customer(full_name, email, phone, licence_number) Customer
        +quote_rental(car_id, pickup_id, return_id, start, end) dict
        +rent_car(customer_id, car_id, pickup_id, return_id, start, end) Rental
        +return_car(rental_id, return_date, return_garage_id) Rental
        +can_accept_return(rental, garage) bool
        +return_options(rental_id) list~dict~
        +search_available_cars(garage_id, state, car_type, max_rate) list~Car~
        +search_cars(..., available_only) list~Car~
        +list_garages_with_space() list~Garage~
        +generate_report() dict
        +export_to_csv(kind, path) int
        +import_from_csv(kind, path) dict
    }

    Car <|-- EconomyCar : inherits
    Car <|-- SUV : inherits
    Car <|-- LuxuryCar : inherits

    Garage "1" --> "0..*" Car : stores
    Garage "1" --> "0..*" Rental : pickup garage
    Garage "1" --> "0..*" Rental : return garage
    Customer "1" --> "0..*" Rental : rents
    Car "1" --> "0..*" Rental : rented in

    RentalAgency ..> Garage : uses
    RentalAgency ..> Car : uses
    RentalAgency ..> Customer : uses
    RentalAgency ..> Rental : uses

    note for Rental "total = car.calculate_price(days)\n+ late fee (extra days x rate x 1.5)\n+ ONE_WAY_FEE (50.00) if pickup != return"
    note for Garage "has_space() = car_count() < capacity\nA rented car keeps its space until returned"
```

### Pricing per subclass (polymorphism)

| Class | `calculate_price(days)` |
|-------|-------------------------|
| `EconomyCar` | `rate × days`, 10% off for 7+ days |
| `SUV` | `rate × days + 15.00 × days` |
| `LuxuryCar` | `rate × max(days, 2) × 1.25` |

## 2. Custom exceptions

```mermaid
classDiagram
    direction TB

    class Exception {
        <<built-in>>
    }
    class RentalError {
        <<base>>
    }
    class CarNotAvailableError {
        HTTP 409
    }
    class InvalidDateError {
        HTTP 400
    }
    class NotFoundError {
        HTTP 404
        +str entity
        +entity_id
    }
    class GarageFullError {
        HTTP 409
        +str garage_name
        +int capacity
    }
    class WrongGarageError {
        HTTP 400
        +str plate_number
        +str requested
        +str actual
    }
    class RentalAlreadyClosedError {
        HTTP 409
        +int rental_id
    }

    Exception <|-- RentalError
    RentalError <|-- CarNotAvailableError
    RentalError <|-- InvalidDateError
    RentalError <|-- NotFoundError
    RentalError <|-- GarageFullError
    RentalError <|-- WrongGarageError
    RentalError <|-- RentalAlreadyClosedError
```

## 3. Layers (who calls whom)

```mermaid
classDiagram
    direction LR

    class cli_py {
        <<interface>>
        menu loop
    }
    class FastAPI_routes {
        <<interface>>
        routes/*.py
    }
    class RentalAgency {
        <<service>>
    }
    class storage_csv {
        <<module>>
        import_*/export_*
    }
    class Models {
        <<SQLAlchemy>>
        Garage, Car, Customer, Rental
    }
    class PostgreSQL {
        <<database>>
    }

    cli_py ..> RentalAgency : calls
    FastAPI_routes ..> RentalAgency : calls
    RentalAgency ..> storage_csv : CSV files
    RentalAgency ..> Models : business rules
    Models ..> PostgreSQL : SQLAlchemy session
```
