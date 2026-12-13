"""Tests for CSV import and export."""

from decimal import Decimal
from pathlib import Path

import pytest

from app import storage_csv

DATA = Path(__file__).resolve().parent.parent / "data"


def write(path, text):
    """Write ``text`` to ``path`` and return the path."""
    path.write_text(text, encoding="utf-8")
    return path


def test_missing_file_is_handled(agency, tmp_path):
    """A missing file raises a friendly FileNotFoundError instead of crashing."""
    with pytest.raises(FileNotFoundError, match="CSV file not found"):
        agency.import_from_csv("fleet", tmp_path / "nope.csv")


def test_missing_header_column_raises(tmp_path):
    """Missing columns are listed in the ValueError message."""
    path = write(tmp_path / "cars.csv", "plate_number,brand\nA-1,Kia\n")
    with pytest.raises(ValueError, match="car_type") as info:
        storage_csv.import_fleet(path)
    assert "garage_name" in str(info.value)


def test_bad_rows_rejected_with_row_number(tmp_path):
    """Bad rows are skipped with their line number; good rows are kept."""
    path = write(
        tmp_path / "cars.csv",
        "plate_number,car_type,brand,model,year,daily_rate,garage_name\n"
        "A-1,economy,Kia,Rio,abc,30,G\n"
        "A-2,truck,Volvo,FH,2020,90,G\n"
        "A-3,suv,Kia,Sportage,2021,50,Unknown\n"
        "A-4,suv,Kia,Sportage,2021,50,G\n",
    )
    valid, rejected = storage_csv.import_fleet(path, garage_names={"G"})
    assert [row["plate_number"] for row in valid] == ["A-4"]
    assert [item["row"] for item in rejected] == [2, 3, 4]
    assert "year" in rejected[0]["reason"]
    assert "truck" in rejected[1]["reason"]
    assert "Unknown" in rejected[2]["reason"]


def test_unknown_garage_name_rejected_on_import(agency, ny, tmp_path):
    """A car row naming a garage that does not exist is rejected."""
    path = write(
        tmp_path / "cars.csv",
        "plate_number,car_type,brand,model,year,daily_rate,garage_name\n"
        "A-1,economy,Kia,Rio,2020,30,New York Central\n"
        "A-2,economy,Kia,Rio,2020,30,Atlantis\n",
    )
    result = agency.import_from_csv("fleet", path)
    assert result["imported"] == 1
    assert result["rejected"] == [
        {"row": 3, "reason": "garage 'Atlantis' does not exist"}
    ]


@pytest.mark.parametrize(
    "row, reason",
    [
        ("G1,,Texas,3", "location is empty"),
        ("G1,1 Road,,3", "state is empty"),
        ("G1,1 Road,Texas,0", "capacity must be greater than 0"),
        ("G1,1 Road,Texas,-2", "capacity must be greater than 0"),
        ("G1,1 Road,Texas,big", "capacity 'big' is not a whole number"),
    ],
)
def test_bad_garage_rows_rejected(tmp_path, row, reason):
    """Garage rows need a location, a state and a positive whole capacity."""
    path = write(tmp_path / "g.csv", f"name,location,state,capacity\n{row}\n")
    valid, rejected = storage_csv.import_garages(path)
    assert valid == []
    assert len(rejected) == 1 and rejected[0]["row"] == 2
    assert reason in rejected[0]["reason"]


def test_round_trip_fleet(agency, economy, suv, luxury, tmp_path):
    """Exporting then importing the fleet gives back the same data."""
    path = tmp_path / "fleet.csv"
    assert agency.export_to_csv("fleet", path) == 3
    valid, rejected = storage_csv.import_fleet(path)
    assert rejected == []
    expected = [
        {
            "plate_number": car.plate_number,
            "car_type": car.car_type,
            "brand": car.brand,
            "model": car.model,
            "year": car.year,
            "daily_rate": Decimal(car.daily_rate),
            "garage_name": car.garage.name,
        }
        for car in (economy, suv, luxury)
    ]
    for row in valid:
        row.pop("row")
    assert sorted(valid, key=lambda r: r["plate_number"]) == sorted(
        expected, key=lambda r: r["plate_number"]
    )


def test_round_trip_garages(agency, ny, boston, tmp_path):
    """Exporting then importing garages keeps location, state and capacity."""
    path = tmp_path / "garages.csv"
    agency.export_to_csv("garages", path)
    valid, _ = storage_csv.import_garages(path)
    assert {(r["name"], r["location"], r["state"], r["capacity"]) for r in valid} == {
        (g.name, g.location, g.state, g.capacity) for g in (ny, boston)
    }


def test_sample_data_imports(agency):
    """The sample files in data/ import cleanly, garages before cars."""
    assert agency.import_from_csv("garages", DATA / "garages.csv")["rejected"] == []
    cars = agency.import_from_csv("fleet", DATA / "cars.csv")
    assert cars["rejected"] == [] and cars["imported"] >= 10
    customers = agency.import_from_csv("customers", DATA / "customers.csv")
    assert customers == {"imported": 5, "rejected": []}


def test_bad_sample_file_rejects_rows(agency):
    """cars_bad.csv has 4 broken rows and 1 good one."""
    agency.import_from_csv("garages", DATA / "garages.csv")
    result = agency.import_from_csv("fleet", DATA / "cars_bad.csv")
    assert result["imported"] == 1
    assert len(result["rejected"]) == 4


def test_export_rentals(agency, customer, economy, ny, chicago, tmp_path):
    """The rentals export includes both garages and the one-way flag."""
    from datetime import date, timedelta

    today = date.today()
    agency.rent_car(
        customer.id, economy.id, ny.id, chicago.id, today, today + timedelta(1)
    )
    path = tmp_path / "rentals.csv"
    agency.export_to_csv("rentals", path)
    text = path.read_text(encoding="utf-8")
    assert text.splitlines()[0] == ",".join(storage_csv.RENTAL_COLUMNS)
    assert "New York Central,Chicago Loop,yes" in text
