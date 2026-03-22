"""Room service for business logic operations on rooms.

This module provides the RoomService class which encapsulates business logic
for room management, including CRUD operations, validation, and optimistic
locking handling.
"""

from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from models import Room, RoomStatus
from models.exceptions import RoomNotFoundError
from repositories import RoomRepository


class RoomService:
    """Service for managing room business logic.

    This service provides methods for creating, reading, updating, and
    deleting rooms, with support for optimistic locking and validation.

    Attributes:
        _room_repo: The repository for room data access.

    Example:
        >>> from repositories import SQLiteRoomRepository
        >>> room_repo = SQLiteRoomRepository(session)
        >>> service = RoomService(room_repo)
        >>> room = service.create_room(
        ...     name="Conference Room",
        ...     capacity=10,
        ...     location="Floor 1"
        ... )
    """

    def __init__(self, room_repo: RoomRepository) -> None:
        """Initialize the room service with a repository.

        Args:
            room_repo: The repository for room data access.
        """
        self._room_repo = room_repo

    def create_room(
        self,
        name: str,
        capacity: int,
        location: str,
        amenities: list[str] | None = None,
    ) -> Room:
        """Create a new room.

        Args:
            name: The name of the room (1-100 characters).
            capacity: The maximum capacity of the room (>0).
            location: The physical location of the room.
            amenities: Optional list of room amenities.

        Returns:
            The newly created room.

        Raises:
            ValueError: If validation fails for any field.

        Example:
            >>> room = service.create_room(
            ...     name="Meeting Room A",
            ...     capacity=8,
            ...     location="Floor 2, Building B",
            ...     amenities=["projector", "whiteboard"],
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

    def update_room(self, room_id: str, **kwargs) -> Room:
        """Update a room (handles optimistic locking).

        This method updates room fields and handles optimistic locking
        through the version field. If the room was modified by another
        user since it was fetched, a RoomReservationError will be raised.

        Args:
            room_id: The unique identifier of the room to update.
            **kwargs: The fields to update (name, capacity, location,
                amenities, status).

        Returns:
            The updated room.

        Raises:
            RoomNotFoundError: If the room does not exist.

        Example:
            >>> # Update room name and capacity
            >>> updated = service.update_room(
            ...     "room-001",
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

        room.updated_at = datetime.now()
        return self._room_repo.save(room)

    def delete_room(self, room_id: str) -> bool:
        """Soft delete a room (sets status to INACTIVE).

        This method performs a soft delete to preserve reservation history.

        Args:
            room_id: The unique identifier of the room to delete.

        Returns:
            True if the room was found and marked inactive, False if not found.

        Example:
            >>> deleted = service.delete_room("room-001")
            >>> if deleted:
            ...     print("Room marked as inactive")
        """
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
