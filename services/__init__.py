"""Service layer for the Room Reservation Management System.

This module provides business logic services that orchestrate between
repositories and domain models, handling validation, transaction management,
and error handling.

Services:
    RoomService: Manages room CRUD operations with optimistic locking.
    ReservationService: Manages reservations with exclusive transaction locking.
    AuthorizationService: Centralizes permission checking logic.

Example:
    >>> from services import RoomService, ReservationService, AuthorizationService
    >>> from repositories import SQLiteRoomRepository, SQLiteReservationRepository
    >>> room_service = RoomService(room_repo)
    >>> reservation_service = ReservationService(reservation_repo, room_repo)
    >>> auth_service = AuthorizationService(user_repo)
"""

from services.authorization_service import AuthorizationService
from services.reservation_service import ReservationService
from services.room_service import RoomService

__all__ = [
    "AuthorizationService",
    "RoomService",
    "ReservationService",
]
