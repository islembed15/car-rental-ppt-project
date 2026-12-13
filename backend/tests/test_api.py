"""End-to-end tests of the FastAPI routes and the HTTP error mapping."""

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.database import get_session
from app.main import app

TODAY = date.today().isoformat()
END = (date.today() + timedelta(2)).isoformat()


@pytest.fixture
def client(engine):
    """A test client whose routes use the in-memory test database."""
    factory = sessionmaker(bind=engine, expire_on_commit=False)

    def override():
        """Give each request a session on the test database."""
        with factory() as session:
            yield session

    app.dependency_overrides[get_session] = override
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def setup(client):
    """Create two garages (Boston full after one car), two cars, a customer."""
    ny = client.post(
        "/garages",
        json={
            "name": "NY",
            "location": "1 Main St",
            "state": "New York",
            "capacity": 5,
        },
    ).json()
    bos = client.post(
        "/garages",
        json={
            "name": "Boston",
            "location": "2 Elm St",
            "state": "Massachusetts",
            "capacity": 1,
        },
    ).json()
    car = client.post(
        "/cars",
        json={
            "car_type": "suv",
            "plate_number": "NY-1",
            "brand": "Toyota",
            "model": "RAV4",
            "year": 2022,
            "daily_rate": 60,
            "garage_id": ny["id"],
        },
    ).json()
    client.post(
        "/cars",
        json={
            "car_type": "economy",
            "plate_number": "BO-1",
            "brand": "Kia",
            "model": "Rio",
            "year": 2021,
            "daily_rate": 30,
            "garage_id": bos["id"],
        },
    )
    customer = client.post(
        "/customers",
        json={
            "full_name": "Jane Doe",
            "email": "jane@example.com",
            "phone": "555",
            "licence_number": "L-1",
        },
    ).json()
    return {"ny": ny, "bos": bos, "car": car, "customer": customer}


def rent_body(s, pickup, ret):
    """Build a POST /rentals body."""
    return {
        "customer_id": s["customer"]["id"],
        "car_id": s["car"]["id"],
        "pickup_garage_id": pickup,
        "return_garage_id": ret,
        "start_date": TODAY,
        "expected_return_date": END,
    }


def test_quote_includes_one_way_fee(client, setup):
    """The quote comes from Python and includes the one-way fee."""
    response = client.get(
        "/rentals/quote",
        params={
            "car_id": setup["car"]["id"],
            "pickup_garage_id": setup["ny"]["id"],
            "return_garage_id": setup["bos"]["id"],
            "start_date": TODAY,
            "end_date": END,
        },
    )
    assert response.status_code == 200
    assert response.json() == {
        "days": 2,
        "base_price": 150.0,
        "one_way_fee": 50.0,
        "total": 200.0,
    }


def test_wrong_garage_is_400(client, setup):
    """Picking up from the wrong garage returns 400 with a clear message."""
    response = client.post(
        "/rentals", json=rent_body(setup, setup["bos"]["id"], setup["bos"]["id"])
    )
    assert response.status_code == 400
    assert response.json()["error"] == "WrongGarageError"


def test_full_garage_is_409_then_return_elsewhere(client, setup):
    """Returning to a full garage is 409; returning to NY then works."""
    rental = client.post(
        "/rentals", json=rent_body(setup, setup["ny"]["id"], setup["bos"]["id"])
    ).json()
    response = client.post(f"/rentals/{rental['id']}/return", json={"return_date": END})
    assert response.status_code == 409
    assert response.json() == {
        "error": "GarageFullError",
        "detail": "Garage Boston is full (1/1 spaces used)",
    }
    response = client.post(
        f"/rentals/{rental['id']}/return",
        json={"return_date": END, "return_garage_id": setup["ny"]["id"]},
    )
    assert response.status_code == 200
    assert response.json()["one_way_fee"] == 0
    assert response.json()["total_cost"] == 150.0


def test_unavailable_car_is_409_and_unknown_is_404(client, setup):
    """Renting a rented car is 409; an unknown garage is 404."""
    body = rent_body(setup, setup["ny"]["id"], setup["ny"]["id"])
    assert client.post("/rentals", json=body).status_code == 201
    assert client.post("/rentals", json=body).status_code == 409
    assert client.get("/garages/999").status_code == 404


def test_invalid_dates_is_400(client, setup):
    """An end date before the start date is 400."""
    body = rent_body(setup, setup["ny"]["id"], setup["ny"]["id"])
    body["expected_return_date"] = "2000-01-01"
    response = client.post("/rentals", json=body)
    assert response.status_code == 400
    assert response.json()["error"] == "InvalidDateError"


def test_one_way_moves_car_in_listing(client, setup):
    """After a one-way return the car is listed in the new garage."""
    client.post(
        "/garages",
        json={
            "name": "Chicago",
            "location": "3 Oak St",
            "state": "Illinois",
            "capacity": 2,
        },
    )
    chicago = client.get("/garages").json()
    chicago_id = next(g["id"] for g in chicago if g["name"] == "Chicago")
    rental = client.post(
        "/rentals", json=rent_body(setup, setup["ny"]["id"], chicago_id)
    ).json()
    client.post(f"/rentals/{rental['id']}/return", json={"return_date": END})
    cars = client.get(f"/garages/{chicago_id}/cars", params={"available": True}).json()
    assert [c["plate_number"] for c in cars] == ["NY-1"]
    report = client.get("/reports").json()
    assert report["one_way_rentals_count"] == 1
    assert report["cars_per_garage"]["Chicago"] == 1


def test_csv_export_and_import(client, setup):
    """Export returns a CSV file; import reports rejected rows."""
    response = client.get("/export/fleet")
    assert response.status_code == 200
    assert response.text.startswith("plate_number,car_type")
    upload = (
        "plate_number,car_type,brand,model,year,daily_rate,garage_name\n"
        "NEW-1,economy,Kia,Rio,2020,30,NY\n"
        "NEW-2,economy,Kia,Rio,abc,30,NY\n"
    )
    response = client.post(
        "/import/fleet", files={"file": ("cars.csv", upload, "text/csv")}
    )
    assert response.status_code == 200
    assert response.json()["imported"] == 1
    assert response.json()["rejected"][0]["row"] == 3


def test_validation_error_is_422(client):
    """Pydantic rejects a garage with capacity 0 before the service runs."""
    response = client.post(
        "/garages", json={"name": "X", "location": "Y", "state": "Z", "capacity": 0}
    )
    assert response.status_code == 422
