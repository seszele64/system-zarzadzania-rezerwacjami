"""Domain models for the Room Reservation Management System.

This module contains the core domain models and exceptions used throughout
the application.

Models:
    Room: Represents a meeting room with its attributes and status.
    Reservation: Represents a room reservation with time ranges.

Exceptions:
    ReservationError: Base exception for all reservation-related errors.
    RoomNotFoundError: Raised when a room cannot be found.
    ReservationNotFoundError: Raised when a reservation cannot be found.
    InvalidReservationError: Raised when reservation data is invalid.
    RoomUnavailableError: Raised when a room is not available for booking.
    RoomReservationError: Raised for database/general reservation errors.

Example:
    >>> from models import Room, RoomStatus, Reservation
    >>> room = Room(
    ...     id="room-001",
    ...     name="Conference Room A",
    ...     capacity=10,
    ...     location="Floor 1",
    ... )
"""

from models.exceptions import (
    InvalidReservationError,
    ReservationError,
    ReservationNotFoundError,
    RoomNotFoundError,
    RoomReservationError,
    RoomUnavailableError,
)
from models.reservation import Reservation
from models.room import Room, RoomStatus

__all__ = [
    # Exceptions
    "ReservationError",
    "RoomNotFoundError",
    "ReservationNotFoundError",
    "InvalidReservationError",
    "RoomUnavailableError",
    "RoomReservationError",
    # Models
    "Room",
    "RoomStatus",
    "Reservation",
]
