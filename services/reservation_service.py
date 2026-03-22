"""Reservation service for business logic operations on reservations.

This module provides the ReservationService class which encapsulates business
logic for reservation management, including conflict detection, exclusive
transaction locking, and retry logic for database contention.
"""

from __future__ import annotations

import random
import sqlite3
import time
from collections.abc import Callable
from datetime import datetime
from functools import wraps
from typing import TYPE_CHECKING, ParamSpec, TypeVar
from uuid import uuid4

from models import Reservation, Room
from models.exceptions import (
    ForbiddenError,
    InvalidReservationError,
    ReservationNotFoundError,
    RoomNotFoundError,
    RoomReservationError,
    RoomUnavailableError,
)
from services.decorators import require_auth
from validation.business_rules_validator import BusinessRulesValidator

if TYPE_CHECKING:
    from infrastructure.pagination import PaginatedResult
    from repositories import ReservationRepository, RoomRepository
    from services.authorization_service import AuthorizationService


P = ParamSpec("P")
T = TypeVar("T")


def retry_on_locked(max_retries: int = 3, base_delay: float = 0.1):
    """Decorator to retry operations on database lock errors with exponential backoff.

    This decorator catches SQLite "database is locked" errors and retries the
    operation with exponentially increasing delays plus random jitter.

    Args:
        max_retries: Maximum number of retry attempts. Defaults to 3.
        base_delay: Base delay in seconds for exponential backoff. Defaults to 0.1.

    Returns:
        A decorator that wraps the function with retry logic.

    Raises:
        RoomReservationError: If all retries are exhausted.

    Example:
        >>> @retry_on_locked(max_retries=3, base_delay=0.1)
        ... def create_reservation(...):
        ...     # This will retry if database is locked
        ...     pass
    """

    def decorator(func: Callable[P, T]) -> Callable[P, T]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            last_exception: sqlite3.OperationalError | None = None

            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except sqlite3.OperationalError as e:
                    if "database is locked" in str(e).lower():
                        last_exception = e
                        # Exponential backoff with jitter
                        delay = base_delay * (2**attempt) + random.uniform(0, 0.1)
                        time.sleep(delay)
                        continue
                    raise

            # All retries exhausted
            raise RoomReservationError(
                "Unable to complete the reservation. The system is experiencing "
                "high load. Please try again."
            ) from last_exception

        return wrapper

    return decorator


class ReservationService:
    """Service for managing reservation business logic.

        This service provides methods for creating, reading, updating, and
        deleting reservations, with support for exclusive transaction locking
    to prevent race conditions during concurrent bookings.

    Attributes:
            _reservation_repo: The repository for reservation data access.
            _room_repo: The repository for room data access.
            _auth_service: The authorization service for permission checks.

    Example:
            >>> from repositories import (
            ...     SQLiteReservationRepository,
            ...     SQLiteRoomRepository,
            ... )
            >>> reservation_repo = SQLiteReservationRepository(session)
            >>> room_repo = SQLiteRoomRepository(session)
            >>> service = ReservationService(reservation_repo, room_repo)
    """

    def __init__(
        self,
        reservation_repo: ReservationRepository,
        room_repo: RoomRepository,
        validator: BusinessRulesValidator | None = None,
        auth_service: AuthorizationService | None = None,
    ) -> None:
        """Initialize the reservation service with repositories.

        Args:
            reservation_repo: The repository for reservation data access.
            room_repo: The repository for room data access.
            validator: Optional business rules validator. Defaults to new instance.
            auth_service: Optional authorization service for permission checks.
        """
        self._reservation_repo = reservation_repo
        self._room_repo = room_repo
        self._validator = validator or BusinessRulesValidator()
        self._auth_service = auth_service

    @require_auth(auth_service=None)  # type: ignore[arg-type]
    @retry_on_locked(max_retries=3, base_delay=0.1)
    def create_reservation(
        self,
        current_user_id: str,
        room_id: str,
        user_id: str,
        start_time: datetime,
        end_time: datetime,
        title: str,
        created_by: str | None = None,
    ) -> Reservation:
        """Create a new reservation with exclusive lock to prevent race conditions.

        This method uses pessimistic locking (exclusive transaction) to ensure
        that the check-and-create operation is atomic, preventing double bookings
        when multiple users attempt to reserve the same room simultaneously.

        Args:
            current_user_id: The unique identifier of the user making the request.
            room_id: The unique identifier of the room to reserve.
            user_id: The unique identifier of the user making the reservation.
            start_time: When the reservation begins.
            end_time: When the reservation ends.
            title: Title or purpose of the reservation.
            created_by: Optional user ID of who is creating the reservation.

        Returns:
            The newly created reservation.

        Raises:
            UnauthorizedError: If current_user_id is not authenticated or is inactive.
            RoomNotFoundError: If the room does not exist.
            RoomUnavailableError: If room is already booked for the time.
            RoomReservationError: If database lock cannot be acquired.
            InvalidReservationError: If time range is invalid or business
                rules violated.

        Example:
            >>> from datetime import datetime, timedelta
            >>> reservation = service.create_reservation(
            ...     current_user_id="user-001",
            ...     room_id="room-001",
            ...     user_id="user-001",
            ...     title="Team Meeting",
            ...     start_time=datetime.now() + timedelta(hours=1),
            ...     end_time=datetime.now() + timedelta(hours=2),
            ... )
        """
        # Validate time range
        if end_time <= start_time:
            raise InvalidReservationError("End time must be after start time")

        # Validate business rules
        errors = self._validator.validate(start_time, end_time)
        if errors:
            raise InvalidReservationError("; ".join(errors))

        # Validate room exists
        room = self._room_repo.get(room_id)
        if room is None:
            raise RoomNotFoundError(f"Room '{room_id}' not found")

        # Use exclusive transaction to prevent concurrent bookings
        with self._reservation_repo.exclusive_transaction():
            # Check availability WITHIN the lock
            # This ensures no other transaction can create a conflicting reservation
            if not self._is_available(room_id, start_time, end_time):
                raise RoomUnavailableError(
                    f"Room '{room.name}' is not available for the requested time"
                )

            # Create reservation while lock is held
            reservation = Reservation(
                id=str(uuid4()),
                room_id=room_id,
                user_id=user_id,
                title=title,
                start_time=start_time,
                end_time=end_time,
                status="confirmed",
                created_at=datetime.now(),
                updated_at=datetime.now(),
            )

            if created_by:
                reservation.set_created_by(created_by)

            return self._reservation_repo.save(reservation)

    def _is_available(
        self,
        room_id: str,
        start_time: datetime,
        end_time: datetime,
    ) -> bool:
        """Check if room is available for the given time range.

        This method is called WITHIN the exclusive transaction.

        Args:
            room_id: The unique identifier of the room to check.
            start_time: The start of the time range.
            end_time: The end of the time range.

        Returns:
            True if the room is available, False otherwise.
        """
        # Query for overlapping reservations
        existing = self._reservation_repo.find_by_room_and_timerange(
            room_id=room_id,
            start_time=start_time,
            end_time=end_time,
        )
        return len(existing) == 0

    def get_reservation(
        self,
        current_user_id: str,
        reservation_id: str,
    ) -> Reservation | None:
        """Get a reservation by ID.

        Args:
            current_user_id: The unique identifier of the user making the request.
            reservation_id: The unique identifier of the reservation.

        Returns:
            The reservation if found and user has access, None otherwise.

        Raises:
            ForbiddenError: If current user is not owner and not admin.

        Example:
            >>> reservation = service.get_reservation("user-001", "res-001")
            >>> if reservation:
            ...     print(reservation.title)
        """
        reservation = self._reservation_repo.get(reservation_id)
        if reservation is None:
            return None

        # Check if user has permission to view this reservation
        if self._auth_service is None:
            # No auth service configured - allow access (backward compatibility)
            return reservation

        if self._auth_service.can_view_reservation(
            current_user_id, reservation.user_id
        ):
            return reservation

        raise ForbiddenError(
            f"User '{current_user_id}' is not authorized to view this reservation."
        )

    def get_all_reservations(
        self,
        current_user_id: str,
        active_only: bool = True,
    ) -> list[Reservation]:
        """Get all reservations.

        Args:
            current_user_id: The unique identifier of the user making the request.
            active_only: If True, only return confirmed reservations.
                Defaults to True.

        Returns:
            List of reservations. Admins see all reservations, regular users
            see only their own reservations.

        Raises:
            ForbiddenError: If current user is not authorized.

        Example:
            >>> # Admin sees all reservations
            >>> reservations = service.get_all_reservations(current_user_id="admin-001")
            >>> # Regular user sees only their reservations
            >>> reservations = service.get_all_reservations(current_user_id="user-001")
        """
        # If no auth service, return all (backward compatibility)
        if self._auth_service is None:
            all_reservations = self._reservation_repo.get_all()
            if active_only:
                return [r for r in all_reservations if r.status == "confirmed"]
            return all_reservations

        # Admin can see all reservations
        if self._auth_service.is_admin(current_user_id):
            all_reservations = self._reservation_repo.get_all()
            if active_only:
                return [r for r in all_reservations if r.status == "confirmed"]
            return all_reservations

        # Regular users can only see their own reservations
        all_reservations = self._reservation_repo.get_all()
        user_reservations = [
            r for r in all_reservations if r.user_id == current_user_id
        ]
        if active_only:
            return [r for r in user_reservations if r.status == "confirmed"]
        return user_reservations

    def get_all_reservations_paginated(
        self,
        current_user_id: str,
        page: int,
        page_size: int,
        active_only: bool = True,
    ) -> PaginatedResult[Reservation]:
        """Get all reservations with pagination.

        Args:
            current_user_id: The unique identifier of the user making the request.
            page: Page number (1-indexed).
            page_size: Number of items per page.
            active_only: If True, only return confirmed reservations.
                Defaults to True.

        Returns:
            Paginated result containing reservations. Admins see all
            reservations, regular users see only their own.

        Example:
            >>> result = service.get_all_reservations_paginated(
            ...     current_user_id="admin-001", page=1, page_size=10
            ... )
            >>> print(result.items)
            [Reservation(...), ...]
        """
        # If no auth service, use regular paginated result
        if self._auth_service is None:
            return self._reservation_repo.get_all_paginated(
                page, page_size, active_only
            )

        # Admin can see all reservations
        if self._auth_service.is_admin(current_user_id):
            return self._reservation_repo.get_all_paginated(
                page, page_size, active_only
            )

        # Regular users can only see their own reservations
        return self._reservation_repo.find_by_user_id_paginated(
            current_user_id, page, page_size, active_only
        )

    def get_reservations_by_user_paginated(
        self,
        current_user_id: str,
        user_id: str,
        page: int,
        page_size: int,
        active_only: bool = True,
    ) -> PaginatedResult[Reservation]:
        """Get user reservations with pagination.

        Args:
            current_user_id: The unique identifier of the user making the request.
            user_id: The unique identifier of the user whose reservations to fetch.
            page: Page number (1-indexed).
            page_size: Number of items per page.
            active_only: If True, only return confirmed reservations.
                Defaults to True.

        Returns:
            Paginated result containing user's reservations.

        Raises:
            ForbiddenError: If current_user_id is not authorized to view
                user_id's reservations.

        Example:
            >>> result = service.get_reservations_by_user_paginated(
            ...     current_user_id="admin-001",
            ...     user_id="user-001",
            ...     page=1,
            ...     page_size=10
            ... )
            >>> print(result.items)
            [Reservation(...), ...]
        """
        # Check if user has permission to view this user's reservations
        if self._auth_service is None:
            return self._reservation_repo.find_by_user_id_paginated(
                user_id, page, page_size, active_only
            )

        # Admin can view any user's reservations
        if self._auth_service.is_admin(current_user_id):
            return self._reservation_repo.find_by_user_id_paginated(
                user_id, page, page_size, active_only
            )

        # Regular users can only view their own reservations
        if current_user_id != user_id:
            raise ForbiddenError(
                f"User '{current_user_id}' is not authorized to view "
                f"reservations for user '{user_id}'."
            )

        return self._reservation_repo.find_by_user_id_paginated(
            user_id, page, page_size, active_only
        )

    def get_reservations_by_room(
        self,
        current_user_id: str,
        room_id: str,
        active_only: bool = True,
    ) -> list[Reservation]:
        """Get all reservations for a specific room.

        Args:
            current_user_id: The unique identifier of the user making the request.
            room_id: The unique identifier of the room.
            active_only: If True, only return confirmed reservations.
                Defaults to True.

        Returns:
            List of reservations for the room.

        Example:
            >>> reservations = service.get_reservations_by_room(
            ...     current_user_id="user-001", room_id="room-001"
            ... )
        """
        return self._reservation_repo.find_by_room_id(room_id, active_only=active_only)

    def get_reservations_by_user(
        self,
        current_user_id: str,
        user_id: str,
        active_only: bool = True,
    ) -> list[Reservation]:
        """Get all reservations for a specific user.

        Args:
            current_user_id: The unique identifier of the user making the request.
            user_id: The unique identifier of the user.
            active_only: If True, only return confirmed reservations.
                Defaults to True.

        Returns:
            List of reservations for the user.

        Raises:
            ForbiddenError: If current_user_id is not authorized to view
                user_id's reservations.

        Example:
            >>> reservations = service.get_reservations_by_user(
            ...     current_user_id="user-001", user_id="user-001"
            ... )
        """
        # Check if user has permission to view this user's reservations
        if self._auth_service is None:
            return self._reservation_repo.find_by_user_id(
                user_id, active_only=active_only
            )

        # Admin can view any user's reservations
        if self._auth_service.is_admin(current_user_id):
            return self._reservation_repo.find_by_user_id(
                user_id, active_only=active_only
            )

        # Regular users can only view their own reservations
        if current_user_id != user_id:
            raise ForbiddenError(
                f"User '{current_user_id}' is not authorized to view "
                f"reservations for user '{user_id}'."
            )

        return self._reservation_repo.find_by_user_id(user_id, active_only=active_only)

    def cancel_reservation(
        self,
        current_user_id: str,
        reservation_id: str,
        updated_by: str | None = None,
    ) -> Reservation:
        """Cancel a reservation.

        Args:
            current_user_id: The unique identifier of the user making the request.
            reservation_id: The unique identifier of the reservation to cancel.
            updated_by: Optional user ID of who is cancelling the reservation.

        Returns:
            The cancelled reservation.

        Raises:
            ReservationNotFoundError: If the reservation does not exist.
            ForbiddenError: If current user is not owner and not admin.

        Example:
            >>> cancelled = service.cancel_reservation("user-001", "res-001")
        """
        reservation = self._reservation_repo.get(reservation_id)
        if reservation is None:
            raise ReservationNotFoundError(f"Reservation '{reservation_id}' not found")

        # Check if user has permission to cancel this reservation
        if (
            self._auth_service is not None
            and not self._auth_service.can_manage_reservation(
                current_user_id, reservation.user_id
            )
        ):
            raise ForbiddenError(
                f"User '{current_user_id}' is not authorized to cancel "
                f"this reservation."
            )

        reservation.cancel()

        if updated_by:
            reservation.set_updated_by(updated_by)

        return self._reservation_repo.save(reservation)

    @require_auth(auth_service=None)  # type: ignore[arg-type]
    def get_available_rooms(
        self,
        current_user_id: str,
        start_time: datetime,
        end_time: datetime,
    ) -> list[Room]:
        """Get all available rooms for a given time range.

        Args:
            current_user_id: The unique identifier of the user making the request.
            start_time: The start of the time range.
            end_time: The end of the time range.

        Returns:
            List of rooms that are available for the entire time range.

        Raises:
            UnauthorizedError: If current_user_id is not authenticated or is inactive.

        Example:
            >>> from datetime import datetime, timedelta
            >>> available = service.get_available_rooms(
            ...     current_user_id="user-001",
            ...     start_time=datetime.now() + timedelta(hours=1),
            ...     end_time=datetime.now() + timedelta(hours=2),
            ... )
        """
        # Get all active rooms
        all_rooms = self._room_repo.get_all(include_inactive=False)

        # Filter out rooms with conflicts
        available_rooms = []
        for room in all_rooms:
            if self._is_available(room.id, start_time, end_time):
                available_rooms.append(room)

        return available_rooms

    def check_room_availability(
        self,
        current_user_id: str,
        room_id: str,
        start_time: datetime,
        end_time: datetime,
    ) -> bool:
        """Check if a room is available for the given time range.

        This method validates the room exists and has no overlapping
        confirmed reservations for the specified time range.

        Args:
            current_user_id: The unique identifier of the user making the request.
            room_id: The unique identifier of the room.
            start_time: The start of the time range to check.
            end_time: The end of the time range to check.

        Returns:
            True if the room is available, False otherwise.

        Raises:
            RoomNotFoundError: If the room does not exist.
            ValueError: If start_time is not before end_time.
        """
        # Validate room exists
        room = self._room_repo.get(room_id)
        if room is None:
            raise RoomNotFoundError(f"Room '{room_id}' not found")

        # Validate time range
        if start_time >= end_time:
            raise ValueError(
                f"Invalid time range: start_time ({start_time}) must be before "
                f"end_time ({end_time})"
            )

        # Check for overlapping reservations
        overlapping = self._reservation_repo.find_by_room_and_timerange(
            room_id=room_id,
            start_time=start_time,
            end_time=end_time,
            active_only=True,
        )

        return len(overlapping) == 0

    def find_conflicts(
        self,
        current_user_id: str,
        room_id: str,
        start_time: datetime,
        end_time: datetime,
    ) -> list[Reservation]:
        """Find reservations that conflict with the given time range.

        Args:
            current_user_id: The unique identifier of the user making the request.
            room_id: The unique identifier of the room.
            start_time: The start of the time range.
            end_time: The end of the time range.

        Returns:
            List of reservations that overlap with the specified time range.

        Raises:
            ValueError: If start_time is not before end_time.
        """
        # Validate time range
        if start_time >= end_time:
            raise ValueError(
                f"Invalid time range: start_time ({start_time}) must be before "
                f"end_time ({end_time})"
            )

        return self._reservation_repo.find_by_room_and_timerange(
            room_id=room_id,
            start_time=start_time,
            end_time=end_time,
            active_only=True,
        )
