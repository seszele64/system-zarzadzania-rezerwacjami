"""Repository layer for the Room Reservation Management System.

This module provides data access abstractions and concrete implementations
for Room and Reservation entities.

Repositories:
    RoomRepository: Abstract base class for room data access.
    ReservationRepository: Abstract base class for reservation data access.
    UserRepository: Abstract base class for user data access.

Exceptions:
    RepositoryError: Base exception for repository operations.

Example:
    >>> from repositories import SQLiteRoomRepository, SQLiteReservationRepository
    >>> from sqlmodel import Session
    >>> session = Session(engine)
    >>> room_repo = SQLiteRoomRepository(session)
    >>> reservation_repo = SQLiteReservationRepository(session)
"""

from repositories.base import (
    ReservationRepository,
    RoomRepository,
    UserRepository,
)
from repositories.reservation_repository import SQLiteReservationRepository
from repositories.room_repository import SQLiteRoomRepository

__all__ = [
    # Abstract base classes
    "RoomRepository",
    "ReservationRepository",
    "UserRepository",
    # Concrete implementations
    "SQLiteRoomRepository",
    "SQLiteReservationRepository",
]
