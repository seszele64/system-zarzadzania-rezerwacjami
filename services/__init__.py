"""Service layer for the Room Reservation Management System.

This module provides business logic services that orchestrate between
repositories and domain models, handling validation, transaction management,
and error handling.

Services:
    RoomService: Manages room CRUD operations with optimistic locking.
    ReservationService: Manages reservations with exclusive transaction locking.
    AuthorizationService: Centralizes permission checking logic.

Decorators:
    require_admin: Decorator requiring admin role for the operation.
    require_auth: Decorator requiring authenticated user for the operation.
    require_owner_or_admin: Decorator requiring user owns the resource or is admin.

Example:
    >>> from services import RoomService, ReservationService, AuthorizationService
    >>> from repositories import SQLiteRoomRepository, SQLiteReservationRepository
    >>> room_service = RoomService(room_repo)
    >>> reservation_service = ReservationService(reservation_repo, room_repo)
    >>> auth_service = AuthorizationService(user_repo)
"""

from services.authorization_service import AuthorizationService
from services.decorators import (
    require_admin,
    require_auth,
    require_owner_or_admin,
)
from services.reservation_service import ReservationService
from services.room_service import RoomService

__all__ = [
    "AuthorizationService",
    "require_admin",
    "require_auth",
    "require_owner_or_admin",
    "ReservationService",
    "RoomService",
]
