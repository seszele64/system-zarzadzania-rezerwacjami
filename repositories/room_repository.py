"""SQLite implementation of RoomRepository.

This module provides the concrete SQLite implementation of the RoomRepository
abstract base class, using SQLModel for ORM operations.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlmodel import Session

from infrastructure.pagination import PaginatedResult
from models import Room, RoomStatus
from models.exceptions import RoomReservationError
from models.schemas import RoomDTO
from repositories.base import RoomRepository


class SQLiteRoomRepository(RoomRepository):
    """SQLite implementation of RoomRepository using SQLModel.

    This repository provides CRUD operations for Room entities using
    SQLite as the underlying storage. It supports soft deletes by
    updating the status field to INACTIVE instead of removing records.

    Attributes:
        _session: The SQLModel Session for database operations.

    Example:
        >>> from sqlmodel import create_engine, Session
        >>> engine = create_engine("sqlite:///rooms.db")
        >>> session = Session(engine)
        >>> repo = SQLiteRoomRepository(session)
        >>> room = repo.get("room-001")
    """

    def __init__(self, session: Session) -> None:
        """Initialize the repository with a database session.

        Args:
            session: The SQLModel Session for database operations.
        """
        self._session = session

    def get(self, room_id: str) -> Room | None:
        """Retrieve a room by its unique identifier.

        Args:
            room_id: The unique identifier of the room.

        Returns:
            The Room if found, None otherwise.

        Example:
            >>> room = repo.get("room-001")
            >>> if room:
            ...     print(room.name)
        """
        return self._session.get(Room, room_id)

    def get_all(self, include_inactive: bool = False) -> list[Room]:
        """Retrieve all rooms.

        Args:
            include_inactive: If True, include INACTIVE and MAINTENANCE rooms.
                Defaults to False, returning only ACTIVE rooms.

        Returns:
            List of rooms matching the filter criteria.

        Example:
            >>> # Get only active rooms
            >>> active_rooms = repo.get_all()
            >>> # Get all rooms including inactive
            >>> all_rooms = repo.get_all(include_inactive=True)
        """
        if include_inactive:
            statement = select(Room)
        else:
            statement = select(Room).where(Room.status == RoomStatus.ACTIVE)

        results = self._session.exec(statement)
        return list(results.scalars().all())

    def get_all_paginated(
        self,
        page: int,
        page_size: int,
        include_inactive: bool = False,
    ) -> PaginatedResult[Room]:
        """Retrieve all rooms with pagination.

        Args:
            page: Page number (1-indexed).
            page_size: Number of items per page.
            include_inactive: If True, include INACTIVE and MAINTENANCE rooms.

        Returns:
            Paginated result containing rooms for the requested page.
        """
        # Get all rooms (or filtered)
        all_rooms = self.get_all(include_inactive=include_inactive)

        # Calculate pagination
        total = len(all_rooms)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        page_items = all_rooms[start_idx:end_idx]

        return PaginatedResult[Room](
            items=page_items,
            total=total,
            page=page,
            page_size=page_size,
        )

    def save(self, room: Room) -> Room:
        """Save or update a room.

        If the room exists (based on id), it will be updated using
        optimistic locking (version check). If it doesn't exist, a new
        room will be created.

        Args:
            room: The room to save.

        Returns:
            The saved room with updated timestamps.

        Raises:
            RoomReservationError: If optimistic lock fails (version mismatch).

        Example:
            >>> room = Room(
            ...     id="new-room",
            ...     name="Meeting Room",
            ...     capacity=8,
            ...     location="Floor 2",
            ... )
            >>> saved = repo.save(room)
        """
        from datetime import datetime

        # Check if room exists for optimistic locking
        existing = self._session.get(Room, room.id)

        if existing is not None:
            # Optimistic locking: check version
            if room.version != existing.version:
                raise RoomReservationError(
                    f"Room '{room.id}' was modified by another user. "
                    "Please refresh and try again."
                )
            # Increment version for updates
            room.version = existing.version + 1

        room.updated_at = datetime.now()
        self._session.add(room)
        self._session.commit()
        self._session.refresh(room)
        return room

    def delete(self, room_id: str) -> bool:
        """Soft delete a room by setting status to INACTIVE.

        This method performs a soft delete to preserve reservation history.
        The room's status is changed to INACTIVE instead of removing the record.

        Args:
            room_id: The unique identifier of the room to delete.

        Returns:
            True if the room was found and marked inactive, False if not found.

        Example:
            >>> deleted = repo.delete("room-001")
            >>> if deleted:
            ...     print("Room marked as inactive")
        """
        room = self._session.get(Room, room_id)
        if room is None:
            return False

        room.status = RoomStatus.INACTIVE
        room.updated_at = datetime.now()
        self._session.add(room)
        self._session.commit()
        return True

    def get_by_name(self, name: str) -> Room | None:
        """Find a room by its name using case-insensitive comparison.

        Args:
            name: The name of the room to find (case-insensitive).

        Returns:
            The Room if found, None otherwise.

        Example:
            >>> room = repo.get_by_name("Conference Room A")
            >>> room = repo.get_by_name("CONFERENCE ROOM A")  # Also matches
        """
        statement = select(Room).where(func.lower(Room.name) == func.lower(name))
        result = self._session.exec(statement).scalars().first()
        return result

    def exists_by_name(
        self,
        name: str,
        exclude_id: str | None = None,
    ) -> bool:
        """Check if a room with the given name exists.

        Uses case-insensitive comparison to find matching rooms.

        Args:
            name: The name to search for (case-insensitive).
            exclude_id: If provided, exclude this room ID from the check.
                Useful for "update" scenarios where you want to check if
                another room already has the name you're setting.

        Returns:
            True if a room with the matching name exists (and is not
                excluded by exclude_id), False otherwise.

        Example:
            >>> # Check if any room named "Conference Room A" exists
            >>> repo.exists_by_name("Conference Room A")
            True
            >>> # Check excluding a specific room (for updates)
            >>> repo.exists_by_name("Conference Room A", exclude_id="room-001")
            False
        """
        statement = select(Room).where(func.lower(Room.name) == func.lower(name))

        if exclude_id is not None:
            statement = statement.where(Room.id != exclude_id)

        result = self._session.exec(statement).scalars().first()
        return result is not None

    def filter_by_location(self, location: str) -> list[Room]:
        """Filter rooms by location substring.

        Args:
            location: The location substring to search for (case-insensitive).

        Returns:
            List of rooms whose location contains the search string.

        Example:
            >>> # Find all rooms on Floor 1
            >>> rooms = repo.filter_by_location("Floor 1")
        """
        statement = select(Room).where(Room.location.contains(location))
        results = self._session.exec(statement)
        return list(results.scalars().all())

    def filter_by_status(self, status: str | RoomStatus) -> list[Room]:
        """Filter rooms by status.

        Args:
            status: The RoomStatus value to filter by (e.g., "active",
                "inactive", "maintenance"). Can be a RoomStatus enum or string.

        Returns:
            List of rooms with the specified status.

        Example:
            >>> from models import RoomStatus
            >>> maintenance_rooms = repo.filter_by_status(RoomStatus.MAINTENANCE)
        """
        if status is not None:
            # Handle enum directly
            if isinstance(status, RoomStatus):
                room_status = status
            elif isinstance(status, str):
                try:
                    room_status = RoomStatus(status)
                except (ValueError, TypeError):
                    return []
            else:
                raise TypeError(
                    f"status must be str or RoomStatus, got {type(status).__name__}"
                )

            statement = select(Room).where(Room.status == room_status)
            results = self._session.exec(statement)
            return list(results.scalars().all())
        return []

    def to_dto(self, room: Room) -> RoomDTO:
        """Convert a Room ORM entity to RoomDTO.

        Args:
            room: The Room ORM entity to convert.

        Returns:
            A RoomDTO instance with data from the Room entity.
        """
        return RoomDTO.from_orm(room)

    def get_dto(self, room_id: str) -> RoomDTO | None:
        """Retrieve a room by ID as RoomDTO.

        Args:
            room_id: The unique identifier of the room.

        Returns:
            The RoomDTO if found, None otherwise.
        """
        room = self.get(room_id)
        return self.to_dto(room) if room else None

    def get_all_dto(self, include_inactive: bool = False) -> list[RoomDTO]:
        """Retrieve all rooms as RoomDTOs.

        Args:
            include_inactive: If True, include INACTIVE and MAINTENANCE rooms.
                Defaults to False, returning only ACTIVE rooms.

        Returns:
            List of RoomDTOs matching the filter criteria.
        """
        rooms = self.get_all(include_inactive=include_inactive)
        return [self.to_dto(room) for room in rooms]

    def get_all_dto_paginated(
        self,
        page: int,
        page_size: int,
        include_inactive: bool = False,
    ) -> PaginatedResult[RoomDTO]:
        """Retrieve all rooms as RoomDTOs with pagination.

        Args:
            page: Page number (1-indexed).
            page_size: Number of items per page.
            include_inactive: If True, include INACTIVE and MAINTENANCE rooms.

        Returns:
            Paginated result containing RoomDTOs for the requested page.
        """
        rooms = self.get_all(include_inactive=include_inactive)
        total = len(rooms)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        page_items = rooms[start_idx:end_idx]
        dtos = [self.to_dto(room) for room in page_items]

        return PaginatedResult[RoomDTO](
            items=dtos,
            total=total,
            page=page,
            page_size=page_size,
        )

    def get_by_location_dto(self, location: str) -> list[RoomDTO]:
        """Get rooms by location as RoomDTOs.

        Args:
            location: The location substring to search for.

        Returns:
            List of RoomDTOs at the specified location.
        """
        rooms = self.filter_by_location(location)
        return [self.to_dto(room) for room in rooms]
