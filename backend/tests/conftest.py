"""Shared pytest fixtures.

Every test gets a brand-new in-memory SQLite database, so tests never touch
the real PostgreSQL data and cannot affect each other.
"""

import os

# Must be set before ``app.database`` is imported (it reads the variable at
# import time). The tests below use their own engine anyway.
os.environ.setdefault("DATABASE_URL", "sqlite://")

import pytest  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

import app.models  # noqa: E402, F401  (registers every table)
from app.database import Base  # noqa: E402
from app.services.rental_agency import RentalAgency  # noqa: E402


@pytest.fixture
def engine():
    """Create an empty in-memory database with all tables."""
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,  # one shared connection keeps the memory DB alive
    )
    Base.metadata.create_all(test_engine)
    yield test_engine
    Base.metadata.drop_all(test_engine)
    test_engine.dispose()


@pytest.fixture
def session(engine):
    """A session bound to the test database, closed after the test."""
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as test_session:
        yield test_session


@pytest.fixture
def agency(session):
    """The service under test."""
    return RentalAgency(session)


@pytest.fixture
def ny(agency):
    """New York garage with room for 2 cars."""
    return agency.add_garage("New York Central", "221 Main Street", "New York", 2)


@pytest.fixture
def boston(agency):
    """Boston garage with room for only 1 car."""
    return agency.add_garage(
        "Boston Back Bay", "45 Boylston Street", "Massachusetts", 1
    )


@pytest.fixture
def chicago(agency):
    """Chicago garage with plenty of room (starts empty)."""
    return agency.add_garage("Chicago Loop", "130 W Madison Street", "Illinois", 3)


@pytest.fixture
def economy(agency, ny):
    """An economy car stored in New York (40.00/day)."""
    return agency.add_car(
        "economy", "NY-100", "Toyota", "Corolla", 2022, "40.00", ny.id
    )


@pytest.fixture
def suv(agency, ny):
    """An SUV stored in New York (60.00/day). New York is now full."""
    return agency.add_car("suv", "NY-200", "Toyota", "RAV4", 2023, "60.00", ny.id)


@pytest.fixture
def luxury(agency, boston):
    """A luxury car stored in Boston (100.00/day). Boston is now full."""
    return agency.add_car(
        "luxury", "BO-300", "BMW", "5 Series", 2024, "100.00", boston.id
    )


@pytest.fixture
def customer(agency):
    """A registered customer."""
    return agency.register_customer(
        "Jane Doe", "jane@example.com", "+1-555-0100", "LIC-12345"
    )
