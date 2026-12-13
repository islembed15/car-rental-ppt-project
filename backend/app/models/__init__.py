"""SQLAlchemy models. Importing this package registers every table on Base."""

from app.models.car import CAR_TYPES, SUV, Car, EconomyCar, LuxuryCar
from app.models.customer import Customer
from app.models.garage import Garage
from app.models.rental import ONE_WAY_FEE, Rental

__all__ = [
    "CAR_TYPES",
    "ONE_WAY_FEE",
    "SUV",
    "Car",
    "Customer",
    "EconomyCar",
    "Garage",
    "LuxuryCar",
    "Rental",
]
