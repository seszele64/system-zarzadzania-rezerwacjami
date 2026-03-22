"""Room service for business logic operations on rooms.

This module provides the RoomService class which encapsulates business logic
for room management, including CRUD operations, validation, and optimistic
locking handling.
"""

from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from models import Room, RoomStatus
from models.exceptions import (
    DuplicateRoomNameError,
    RoomHasActiveReservationsError,
    RoomNotFoundError,
)
from repositories import ReservationRepository, RoomRepository
from services.authorization_service import AuthorizationService
from services.decorators import require_admin


class RoomService:
    """Service for managing room business logic.

    This service provides methods for creating, reading, updating, and
    deleting rooms, with support for optimistic locking and validation.

    Attributes:
        _room_repo: The repository for room data access.
        _reservation_repo: The repository for reservation data access.

    Example:
        >>> from repositories import SQLiteRoomRepository, SQLiteReservationRepository
        >>> room_repo = SQLiteRoomRepository(session)
        >>> reservation_repo = SQLiteReservationRepository(session)
        >>> service = RoomService(room_repo, reservation_repo)
        >>> room = service.create_room(
        ...     name="Conference Room",
        ...     capacity=10,
        ...     location="Floor 1"
        ... )
    """

    def __init__(
        self,
        room_repo: RoomRepository,
        reservation_repo: ReservationRepository,
        auth_service: AuthorizationService | None = None,
    ) -> None:
        """Initialize the room service with repositories.

        Args:
            room_repo: The repository for room data access.
            reservation_repo: The repository for reservation data access.
            auth_service: Optional authorization service for permission checks.
        """
        self._room_repo = room_repo
        self._reservation_repo = reservation_repo
        self._auth_service = auth_service

    @require_admin()
    def create_room(
        self,
        current_user_id: str,
        name: str,
        capacity: int,
        location: str,
        amenities: list[str] | None = None,
        created_by: str | None = None,
    ) -> Room:
        """Create a new room.

        Args:
            current_user_id: The ID of the user creating the room.
            name: The name of the room (1-100 characters).
            capacity: The maximum capacity of the room (>0).
            location: The physical location of the room.
            amenities: Optional list of room amenities.
            created_by: Optional user ID of the person creating the room.

        Returns:
            The newly created room.

        Raises:
            ValueError: If validation fails for any field.
            UnauthorizedError: If current_user_id is not provided.
            ForbiddenError: If current user is not an admin.

        Example:
            >>> room = service.create_room(
            ...     "admin-user-123",
            ...     name="Meeting Room A",
            ...     capacity=8,
            ...     location="Floor 2, Building B",
            ...     amenities=["projector", "whiteboard"],
            ...     created_by="admin-user-123",
            ... )
        """
        room = Room(
            id=str(uuid4()),
            name=name,
            capacity=capacity,
            location=location,
            amenities=amenities or [],
            status=RoomStatus.ACTIVE,
            version=1,
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )

        if created_by is not None:
            room.set_created_by(created_by)

        # Check for duplicate room name before saving
        if self._room_repo.exists_by_name(name):
            raise DuplicateRoomNameError(
                f"A room with the name '{name}' already exists"
            )

        return self._room_repo.save(room)

    def get_room(self, room_id: str) -> Room | None:
        """Get a room by ID.

        Args:
            room_id: The unique identifier of the room.

        Returns:
            The room if found, None otherwise.

        Example:
            >>> room = service.get_room("room-001")
            >>> if room:
            ...     print(room.name)
        """
        return self._room_repo.get(room_id)

    def get_all_rooms(self, include_inactive: bool = False) -> list[Room]:
        """Get all rooms.

        Args:
            include_inactive: If True, include INACTIVE and MAINTENANCE rooms.
                Defaults to False, returning only ACTIVE rooms.

        Returns:
            List of rooms matching the filter criteria.

        Example:
            >>> # Get only active rooms
            >>> active_rooms = service.get_all_rooms()
            >>> # Get all rooms
            >>> all_rooms = service.get_all_rooms(include_inactive=True)
        """
        return self._room_repo.get_all(include_inactive=include_inactive)

    @require_admin()
    def update_room(
        self,
        current_user_id: str,
        room_id: str,
        updated_by: str | None = None,
        **kwargs,
    ) -> Room:
        """Update a room (handles optimistic locking).

        This method updates room fields and handles optimistic locking
        through the version field. If the room was modified by another
        user since it was fetched, a RoomReservationError will be raised.

        Args:
            current_user_id: The ID of the user updating the room.
            room_id: The unique identifier of the room to update.
            updated_by: Optional user ID of the person updating the room.
            **kwargs: The fields to update (name, capacity, location,
                amenities, status).

        Returns:
            The updated room.

        Raises:
            RoomNotFoundError: If the room does not exist.
            UnauthorizedError: If current_user_id is not provided.
            ForbiddenError: If current user is not an admin.

        Example:
            >>> # Update room name and capacity
            >>> updated = service.update_room(
            ...     "admin-user-123",
            ...     "room-001",
            ...     updated_by="admin-user-123",
            ...     name="New Name",
            ...     capacity=12,
            ... )
        """
        room = self._room_repo.get(room_id)
        if room is None:
            raise RoomNotFoundError(f"Room '{room_id}' not found")

        # Update allowed fields
        allowed_fields = {"name", "capacity", "location", "amenities", "status"}
        for key, value in kwargs.items():
            if key in allowed_fields:
                setattr(room, key, value)

        # Check for duplicate room name if name is being updated
        if "name" in kwargs:
            new_name = kwargs["name"]
            if self._room_repo.exists_by_name(new_name, exclude_id=room_id):
                raise DuplicateRoomNameError(
                    f"A room with the name '{new_name}' already exists"
                )

        room.updated_at = datetime.now()

        if updated_by is not None:
            room.set_updated_by(updated_by)

        return self._room_repo.save(room)

    @require_admin()
    def delete_room(
        self,
        current_user_id: str,
        room_id: str,
    ) -> bool:
        """Soft delete a room (sets status to INACTIVE).

        This method performs a soft delete to preserve reservation history.
        The deletion is prevented if the room has any active (confirmed, future-ending)
        reservations.

        Args:
            current_user_id: The ID of the user deleting the room.
            room_id: The unique identifier of the room to delete.

        Returns:
            True if the room was found and marked inactive, False if not found.

        Raises:
            RoomHasActiveReservationsError: If the room has active reservations.
            UnauthorizedError: If current_user_id is not provided.
            ForbiddenError: If current user is not an admin.

        Example:
            >>> deleted = service.delete_room("admin-user-123", "room-001")
            >>> if deleted:
            ...     print("Room marked as inactive")
        """
        if self._reservation_repo.has_active_reservations(room_id):
            raise RoomHasActiveReservationsError(
                f"Cannot delete room '{room_id}' because it has active reservations"
            )
        return self._room_repo.delete(room_id)

    def get_rooms_by_location(self, location: str) -> list[Room]:
        """Filter rooms by location.

        Args:
            location: The location substring to search for (case-insensitive).

        Returns:
            List of rooms whose location contains the search string.

        Example:
            >>> # Find all rooms on Floor 1
            >>> rooms = service.get_rooms_by_location("Floor 1")
        """
        return self._room_repo.filter_by_location(location)

    def get_room_by_name(self, name: str) -> Room | None:
        """Find a room by its exact name.

        Args:
            name: The exact name of the room to find.

        Returns:
            The room if found, None otherwise.

        Example:
            >>> room = service.get_room_by_name("Conference Room A")
        """
        return self._room_repo.get_by_name(name)
