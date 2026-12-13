"""Menu-driven command-line interface for QuickRent.

Run from the ``backend`` folder with ``python cli.py``. All business rules
live in :class:`app.services.rental_agency.RentalAgency`; this file only asks
for input, calls the service and prints the results.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation

from app.database import SessionLocal
from app.exceptions import RentalError
from app.models.car import CAR_TYPES, format_money
from app.services.rental_agency import RentalAgency, default_export_path

MENU = """
==== QuickRent ====
 1. List garages
 2. Add garage
 3. Add car
 4. Register customer
 5. Search available cars (by garage / state / type / max price)
 6. Rent a car
 7. Return a car
 8. Show report
 9. Export data to CSV
10. Import data from CSV
 0. Exit"""

# Default sample file for each importable kind of data.
IMPORT_FILES = {
    "garages": "data/garages.csv",
    "fleet": "data/cars.csv",
    "customers": "data/customers.csv",
}

# ------------------------------------------------------------------ input


def ask_text(prompt: str, default: str | None = None) -> str:
    """Ask until a non-empty answer is given (or return the default)."""
    while True:
        suffix = f" [{default}]" if default else ""
        answer = input(f"{prompt}{suffix}: ").strip()
        if answer:
            return answer
        if default is not None:
            return default
        print("  Please type something.")


def ask_int(prompt: str, minimum: int | None = None, default: int | None = None) -> int:
    """Ask until a whole number (>= ``minimum`` if given) is typed."""
    while True:
        suffix = f" [{default}]" if default is not None else ""
        answer = input(f"{prompt}{suffix}: ").strip()
        if not answer and default is not None:
            return default
        try:
            value = int(answer)
        except ValueError:
            print("  Please enter a whole number.")
            continue
        if minimum is not None and value < minimum:
            print(f"  Please enter a number of at least {minimum}.")
            continue
        return value


def ask_optional_int(prompt: str) -> int | None:
    """Ask for a whole number; an empty answer means 'no value'."""
    while True:
        answer = input(f"{prompt} (Enter to skip): ").strip()
        if not answer:
            return None
        try:
            return int(answer)
        except ValueError:
            print("  Please enter a whole number or press Enter.")


def ask_decimal(prompt: str, optional: bool = False) -> Decimal | None:
    """Ask until a positive number is typed (Enter skips if ``optional``)."""
    while True:
        hint = " (Enter to skip)" if optional else ""
        answer = input(f"{prompt}{hint}: ").strip()
        if not answer and optional:
            return None
        try:
            value = Decimal(answer)
        except InvalidOperation:
            print("  Please enter a number such as 45.50.")
            continue
        if value <= 0:
            print("  The number must be greater than 0.")
            continue
        return value


def ask_date(prompt: str, default: date | None = None) -> date:
    """Ask until a date in YYYY-MM-DD format is typed."""
    while True:
        suffix = f" [{default.isoformat()}]" if default else " (YYYY-MM-DD)"
        answer = input(f"{prompt}{suffix}: ").strip()
        if not answer and default is not None:
            return default
        try:
            return date.fromisoformat(answer)
        except ValueError:
            print("  Please use the format YYYY-MM-DD, e.g. 2026-12-24.")


def ask_choice(prompt: str, options: list[str], default: str | None = None) -> str:
    """Ask until one of ``options`` is typed (case-insensitive)."""
    lowered = [option.lower() for option in options]
    while True:
        answer = ask_text(f"{prompt} ({'/'.join(options)})", default).lower()
        if answer in lowered:
            return answer
        print(f"  Please choose one of: {', '.join(options)}.")


def ask_yes_no(prompt: str) -> bool:
    """Ask a yes/no question and return True for yes."""
    return ask_choice(prompt, ["y", "n"]) == "y"


def ask_id(prompt: str, valid_ids: list[int], default: int | None = None) -> int:
    """Ask until one of ``valid_ids`` is typed."""
    while True:
        value = ask_int(prompt, default=default)
        if value in valid_ids:
            return value
        print(f"  Please choose one of the ids listed: {valid_ids}")


# ------------------------------------------------------------------ output


def print_garages(agency: RentalAgency, only_with_space: bool = False) -> list[int]:
    """Print the garage list and return the ids shown."""
    garages = (
        agency.list_garages_with_space() if only_with_space else agency.list_garages()
    )
    if not garages:
        print("  No garages yet. Add one first (option 2 or 10).")
    for garage in garages:
        flag = "space" if garage.has_space() else "FULL"
        print(f"  #{garage.id:<3} {garage}  [{flag}]")
    return [garage.id for garage in garages]


def print_cars(cars: list) -> list[int]:
    """Print a list of cars with their garage and return their ids."""
    if not cars:
        print("  No cars match.")
    for car in cars:
        print(f"  #{car.id:<3} {car}  @ {car.garage.name}")
    return [car.id for car in cars]


# ------------------------------------------------------------------ actions


def add_garage(agency: RentalAgency) -> None:
    """Ask for the garage details and create it."""
    garage = agency.add_garage(
        ask_text("Name"),
        ask_text("Location (address)"),
        ask_text("State / city"),
        ask_int("Capacity", minimum=1),
    )
    print(f"Garage created: {garage}")


def add_car(agency: RentalAgency) -> None:
    """Ask for the car details and store it in a garage."""
    car_type = ask_choice("Car type", list(CAR_TYPES))
    plate = ask_text("Plate number")
    brand = ask_text("Brand")
    model = ask_text("Model")
    year = ask_int("Year", minimum=1950)
    rate = ask_decimal("Daily rate")
    print("Garages with space:")
    garage_ids = print_garages(agency, only_with_space=True)
    if not garage_ids:
        return
    garage_id = ask_id("Garage id", garage_ids)
    car = agency.add_car(car_type, plate, brand, model, year, rate, garage_id)
    print(f"Car added: {car}")


def register_customer(agency: RentalAgency) -> None:
    """Ask for the customer details and register them."""
    customer = agency.register_customer(
        ask_text("Full name"),
        ask_text("Email"),
        ask_text("Phone"),
        ask_text("Licence number"),
    )
    print(f"Customer registered: {customer}")


def search_cars(agency: RentalAgency) -> None:
    """Ask for optional filters and print the matching available cars."""
    print_garages(agency)
    garage_id = ask_optional_int("Garage id")
    state = input("State (Enter to skip): ").strip() or None
    car_type = input(f"Type {list(CAR_TYPES)} (Enter to skip): ").strip() or None
    max_rate = ask_decimal("Max daily rate", optional=True)
    print_cars(agency.search_available_cars(garage_id, state, car_type, max_rate))


def rent_car(agency: RentalAgency) -> None:
    """Rent flow: pickup garage, car, return garage, dates, quote, confirm."""
    customers = agency.list_customers()
    if not customers:
        print("No customers yet. Register one first (option 4).")
        return
    for customer in customers:
        print(f"  {customer}")
    customer_id = ask_id("Customer id", [customer.id for customer in customers])

    print("Pickup garage:")
    pickup_id = ask_id("Pickup garage id", print_garages(agency))
    print("Available cars in this garage:")
    car_ids = print_cars(agency.list_garage_cars(pickup_id, available_only=True))
    if not car_ids:
        return
    car_id = ask_id("Car id", car_ids)

    print("Return garage (any garage; Enter = same as pickup):")
    return_id = ask_id("Return garage id", print_garages(agency), default=pickup_id)

    start = ask_date("Start date", default=date.today())
    end = ask_date("Expected return date")
    quote = agency.quote_rental(car_id, pickup_id, return_id, start, end)
    print(f"\n  Days:         {quote['days']}")
    print(f"  Base price:   {format_money(quote['base_price'])}")
    print(f"  One-way fee:  {format_money(quote['one_way_fee'])}")
    print(f"  Total:        {format_money(quote['total'])}")
    if not ask_yes_no("Confirm rental?"):
        print("Rental cancelled.")
        return
    rental = agency.rent_car(customer_id, car_id, pickup_id, return_id, start, end)
    print(f"Rental created: {rental}")


def return_car(agency: RentalAgency) -> None:
    """Return flow: rental, optional new garage, date, then a receipt."""
    active = agency.list_rentals(active=True)
    if not active:
        print("There are no active rentals.")
        return
    for rental in active:
        print(f"  {rental}")
    rental = agency.get_rental(ask_id("Rental id", [r.id for r in active]))
    print(f"Planned return garage: {rental.return_garage}")

    return_garage_id = None
    if ask_yes_no("Return to a different garage?"):
        print("Garages that can take the car back:")
        valid_ids = []
        for option in agency.return_options(rental.id):
            if option["can_accept"]:
                valid_ids.append(option["id"])
                print(
                    f"  #{option['id']:<3} {option['name']} ({option['state']}) "
                    f"{option['cars_stored']}/{option['capacity']}  "
                    f"one-way fee: {format_money(option['one_way_fee'])}"
                )
        return_garage_id = ask_id("Return garage id", valid_ids)

    return_date = ask_date("Return date", default=date.today())
    rental = agency.return_car(rental.id, return_date, return_garage_id)
    print_receipt(rental)


def print_receipt(rental) -> None:
    """Print the bill of a closed rental and the car's new location."""
    print("\n------------- RECEIPT -------------")
    print(f"  Rental #{rental.id}  {rental.customer.full_name}")
    print(
        f"  Car:          {rental.car.brand} {rental.car.model} "
        f"({rental.car.plate_number})"
    )
    print(
        f"  Dates:        {rental.start_date} -> {rental.actual_return_date} "
        f"(planned {rental.expected_return_date})"
    )
    print(
        f"  Route:        {rental.pickup_garage.name} -> "
        f"{rental.return_garage.name}"
    )
    print(f"  Base price:   {format_money(rental.base_price())}")
    print(f"  Late fee:     {format_money(rental.calculate_late_fee())}")
    print(f"  One-way fee:  {format_money(rental.calculate_one_way_fee())}")
    print(f"  TOTAL:        {format_money(rental.total_cost)}")
    print(f"  Car is now at {rental.car.garage}")
    print("-----------------------------------")


def show_report(agency: RentalAgency) -> None:
    """Print the agency report."""
    report = agency.generate_report()
    print("\n==== Report ====")
    for key, value in report.items():
        if key == "cars_per_garage":
            print("  cars_per_garage:")
            for garage_name, count in value.items():
                print(f"    {garage_name}: {count}")
        elif key.endswith("revenue"):
            print(f"  {key}: {format_money(value)}")
        else:
            print(f"  {key}: {value}")


def export_csv(agency: RentalAgency) -> None:
    """Export one kind of data, or all of them, to the exports folder."""
    choice = ask_choice(
        "What to export", ["garages", "fleet", "customers", "rentals", "all"]
    )
    kinds = (
        ["garages", "fleet", "customers", "rentals"] if choice == "all" else [choice]
    )
    for kind in kinds:
        path = default_export_path(kind)
        count = agency.export_to_csv(kind, path)
        print(f"  {count} row(s) written to {path}")


def import_csv(agency: RentalAgency) -> None:
    """Import garages, cars or customers from a CSV file."""
    print("Tip: import garages before cars, because cars refer to garages by name.")
    kind = ask_choice("What to import", list(IMPORT_FILES))
    path = ask_text("CSV file path", IMPORT_FILES[kind])
    try:
        result = agency.import_from_csv(kind, path)
    except FileNotFoundError as error:
        print(f"  {error}")
        return
    print(f"  Imported: {result['imported']}")
    for item in result["rejected"]:
        print(f"  Rejected row {item['row']}: {item['reason']}")


def main() -> None:
    """Show the menu in a loop until the user chooses 0."""
    with SessionLocal() as session:
        agency = RentalAgency(session)
        while True:
            print(MENU)
            choice = input("Choose an option: ").strip()
            if choice == "0":
                print("Goodbye!")
                break
            # A business error or bad value never crashes the menu: it is
            # printed and the menu is shown again.
            try:
                if choice == "1":
                    print_garages(agency)
                elif choice == "2":
                    add_garage(agency)
                elif choice == "3":
                    add_car(agency)
                elif choice == "4":
                    register_customer(agency)
                elif choice == "5":
                    search_cars(agency)
                elif choice == "6":
                    rent_car(agency)
                elif choice == "7":
                    return_car(agency)
                elif choice == "8":
                    show_report(agency)
                elif choice == "9":
                    export_csv(agency)
                elif choice == "10":
                    import_csv(agency)
                else:
                    print("Unknown option, please choose 0-10.")
            except RentalError as error:
                print(f"Error: {error}")
            except ValueError as error:
                print(f"Invalid data: {error}")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye!")
