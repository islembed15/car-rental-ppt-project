"""Custom exceptions for the car rental business rules.

Every business error inherits from :class:`RentalError`, so a single
``except RentalError`` (in the CLI) or one exception handler (in the API) can
catch all of them, while code that needs more detail can still catch a
specific subclass.
"""


class RentalError(Exception):
    """Base class for every business-rule error in the rental system."""


class CarNotAvailableError(RentalError):
    """Raised when a car cannot be rented because it is rented or in maintenance."""


class InvalidDateError(RentalError):
    """Raised when dates are in the wrong order or a start date is in the past."""


class NotFoundError(RentalError):
    """Raised when a car, customer, garage or rental id does not exist."""

    def __init__(self, entity: str, entity_id: object) -> None:
        """Build a message such as ``"Garage with id 7 was not found"``."""
        self.entity = entity
        self.entity_id = entity_id
        super().__init__(f"{entity} with id {entity_id} was not found")


class GarageFullError(RentalError):
    """Raised when a garage has no free space to store another car."""

    def __init__(self, garage_name: str, capacity: int) -> None:
        """Build a message naming the full garage and its capacity."""
        self.garage_name = garage_name
        self.capacity = capacity
        super().__init__(
            f"Garage {garage_name} is full ({capacity}/{capacity} spaces used)"
        )


class WrongGarageError(RentalError):
    """Raised when a client tries to pick up a car from a garage it is not in."""

    def __init__(self, plate_number: str, requested: str, actual: str) -> None:
        """Build a message that tells the client where the car really is."""
        self.plate_number = plate_number
        self.requested = requested
        self.actual = actual
        super().__init__(
            f"Car {plate_number} is not stored at {requested}; it is at {actual}"
        )


class RentalAlreadyClosedError(RentalError):
    """Raised when trying to return a rental whose car was already returned."""

    def __init__(self, rental_id: int) -> None:
        """Build a message naming the closed rental."""
        self.rental_id = rental_id
        super().__init__(f"Rental {rental_id} is already closed")
