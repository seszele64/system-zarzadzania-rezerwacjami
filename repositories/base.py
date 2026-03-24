"""Abstract base classes for repositories.

This module defines the interface contracts for data access operations,
enabling different storage backends (SQLite, in-memory, etc.) to be used
interchangeably.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Generator
from contextlib import contextmanager
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime

    from infrastructure.pagination import PaginatedResult
    from models import Reservation, Room
    from models.schemas import ReservationDTO, RoomDTO


class RoomRepository(ABC):
    """Abstract base class for room data access.

    This class defines the contract for room storage operations,
    including CRUD operations and filtering capabilities.

    Implementations must provide concrete storage backend (SQLite,
    PostgreSQL, in-memory, etc.).

    Example:
        >>> class InMemoryRoomRepository(RoomRepository):
        ...     def __init__(self):
        ...         self._rooms = {}
        ...
        ...     def get(self, room_id: str) -> Optional[Room]:
        ...         return self._rooms.get(room_id)
    """

    @abstractmethod
    def get(self, room_id: str) -> Room | None:
        """Retrieve a room by its unique identifier.

        Args:
            room_id: The unique identifier of the room.

        Returns:
            The Room if found, None otherwise.
        """
        pass

    @abstractmethod
    def get_all(self, include_inactive: bool = False) -> list[Room]:
        """Retrieve all rooms.

        Args:
            include_inactive: If True, include INACTIVE and MAINTENANCE rooms.
                Defaults to False, returning only ACTIVE rooms.

        Returns:
            List of rooms matching the filter criteria.
        """
        pass

    @abstractmethod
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
        pass

    @abstractmethod
    def save(self, room: Room) -> Room:
        """Save or update a room.

        If the room exists (based on id), it will be updated.
        If it doesn't exist, a new room will be created.

        Args:
            room: The room to save.

        Returns:
            The saved room with any database-generated fields.
        """
        pass

    @abstractmethod
    def delete(self, room_id: str) -> bool:
        """Delete a room by its identifier.

        Args:
            room_id: The unique identifier of the room to delete.

        Returns:
            True if the room was deleted, False if not found.
        """
        pass

    @abstractmethod
    def get_by_name(self, name: str) -> Room | None:
        """Find a room by its name.

        Args:
            name: The exact name of the room to find.

        Returns:
            The Room if found, None otherwise.
        """
        pass

    @abstractmethod
    def filter_by_location(self, location: str) -> list[Room]:
        """Filter rooms by location.

        Args:
            location: The location substring to search for.

        Returns:
            List of rooms at the specified location.
        """
        pass

    @abstractmethod
    def filter_by_status(self, status: str) -> list[Room]:
        """Filter rooms by status.

        Args:
            status: The RoomStatus value to filter by.

        Returns:
            List of rooms with the specified status.
        """
        pass

    @abstractmethod
    def exists_by_name(self, name: str, exclude_id: str | None = None) -> bool:
        """Check if a room with the given name exists.

        This method is useful for validating unique room names when
        creating or updating rooms.

        Args:
            name: The room name to check for.
            exclude_id: Optional room ID to exclude from the check.
                Useful when updating a room to allow the same name.

        Returns:
            True if a room with the given name exists, False otherwise.
        """
        pass

    @abstractmethod
    def to_dto(self, room: Room) -> RoomDTO:
        """Convert a Room ORM entity to RoomDTO.

        Args:
            room: The Room ORM entity to convert.

        Returns:
            A RoomDTO instance with data from the Room entity.
        """
        pass

    @abstractmethod
    def get_dto(self, room_id: str) -> RoomDTO | None:
        """Retrieve a room by ID as RoomDTO.

        Args:
            room_id: The unique identifier of the room.

        Returns:
            The RoomDTO if found, None otherwise.
        """
        pass

    @abstractmethod
    def get_all_dto(self, include_inactive: bool = False) -> list[RoomDTO]:
        """Retrieve all rooms as RoomDTOs.

        Args:
            include_inactive: If True, include INACTIVE and MAINTENANCE rooms.
                Defaults to False, returning only ACTIVE rooms.

        Returns:
            List of RoomDTOs matching the filter criteria.
        """
        pass

    @abstractmethod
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
        pass

    @abstractmethod
    def get_by_location_dto(self, location: str) -> list[RoomDTO]:
        """Get rooms by location as RoomDTOs.

        Args:
            location: The location substring to search for.

        Returns:
            List of RoomDTOs at the specified location.
        """
        pass


class ReservationRepository(ABC):
    """Abstract base class for reservation data access.

    This class defines the contract for reservation storage operations,
    including CRUD operations and specialized queries for availability
    checking.

    Implementations must provide concrete storage backend and handle
    concurrency control through the exclusive_transaction context manager.

    Example:
        >>> class InMemoryReservationRepository(ReservationRepository):
        ...     def __init__(self):
        ...         self._reservations = {}
        ...
        ...     def get(self, reservation_id: str) -> Optional[Reservation]:
        ...         return self._reservations.get(reservation_id)
    """

    @abstractmethod
    def get(self, reservation_id: str) -> Reservation | None:
        """Retrieve a reservation by its unique identifier.

        Args:
            reservation_id: The unique identifier of the reservation.

        Returns:
            The Reservation if found, None otherwise.
        """
        pass

    @abstractmethod
    def get_all(self) -> list[Reservation]:
        """Retrieve all reservations.

        Returns:
            List of all reservations in the system.
        """
        pass

    @abstractmethod
    def save(self, reservation: Reservation) -> Reservation:
        """Save or update a reservation.

        If the reservation exists (based on id), it will be updated.
        If it doesn't exist, a new reservation will be created.

        Args:
            reservation: The reservation to save.

        Returns:
            The saved reservation with any database-generated fields.
        """
        pass

    @abstractmethod
    def delete(self, reservation_id: str) -> bool:
        """Delete a reservation by its identifier.

        Args:
            reservation_id: The unique identifier of the reservation to delete.

        Returns:
            True if the reservation was deleted, False if not found.
        """
        pass

    @abstractmethod
    def find_by_room_id(
        self,
        room_id: str,
        active_only: bool = True,
    ) -> list[Reservation]:
        """Find all reservations for a specific room.

        Args:
            room_id: The room identifier to search for.
            active_only: If True, only return confirmed reservations.
                Defaults to True.

        Returns:
            List of reservations for the room.
        """
        pass

    @abstractmethod
    def find_by_room_id_paginated(
        self,
        room_id: str,
        page: int,
        page_size: int,
        active_only: bool = True,
    ) -> PaginatedResult[Reservation]:
        """Find all reservations for a specific room with pagination.

        Args:
            room_id: The room identifier to search for.
            page: Page number (1-indexed).
            page_size: Number of items per page.
            active_only: If True, only return confirmed reservations.

        Returns:
            Paginated result containing reservations for the room.
        """
        pass

    @abstractmethod
    def find_by_user_id(
        self,
        user_id: str,
        active_only: bool = True,
    ) -> list[Reservation]:
        """Find all reservations for a specific user.

        Args:
            user_id: The user identifier to search for.
            active_only: If True, only return confirmed reservations.
                Defaults to True.

        Returns:
            List of reservations for the user.
        """
        pass

    @abstractmethod
    def get_all_paginated(
        self,
        page: int,
        page_size: int,
        active_only: bool = True,
    ) -> PaginatedResult[Reservation]:
        """Get all reservations with pagination.

        Args:
            page: Page number (1-indexed).
            page_size: Number of items per page.
            active_only: If True, only return confirmed reservations.

        Returns:
            Paginated result containing reservations for the requested page.
        """
        pass

    @abstractmethod
    def find_by_user_id_paginated(
        self,
        user_id: str,
        page: int,
        page_size: int,
        active_only: bool = True,
    ) -> PaginatedResult[Reservation]:
        """Find all reservations for a specific user with pagination.

        Args:
            user_id: The user identifier to search for.
            page: Page number (1-indexed).
            page_size: Number of items per page.
            active_only: If True, only return confirmed reservations.

        Returns:
            Paginated result containing reservations for the user.
        """
        pass

    @abstractmethod
    def find_by_room_and_timerange(
        self,
        room_id: str,
        start_time: datetime,
        end_time: datetime,
        active_only: bool = True,
    ) -> list[Reservation]:
        """Find reservations for a room within a time range.

        This method is used for conflict detection. It finds all reservations
        that overlap with the specified time range.

        Two time ranges overlap if:
            start_time < existing_end AND existing_start < end_time

        Args:
            room_id: The room identifier to search for.
            start_time: The start of the time range.
            end_time: The end of the time range.
            active_only: If True, only check confirmed reservations.
                Defaults to True.

        Returns:
            List of overlapping reservations.
        """
        pass

    @abstractmethod
    def has_active_reservations(self, room_id: str) -> bool:
        """Check if a room has any active reservations.

        This method is useful when considering room deletion or status
        changes to ensure the operation won't orphan existing reservations.

        Args:
            room_id: The unique identifier of the room to check.

        Returns:
            True if the room has at least one active reservation, False otherwise.
        """
        pass

    @abstractmethod
    @contextmanager
    def exclusive_transaction(self) -> Generator[None, None, None]:
        """Acquire exclusive database lock for transaction.

        This context manager ensures that only one transaction can modify
        reservation data at a time, preventing race conditions during
        concurrent bookings.

        Yields:
            None: The transaction context.

        Raises:
            RoomReservationError: If the database lock cannot be acquired
                due to high contention.

        Example:
            >>> with repository.exclusive_transaction():
            ...     # Critical section - only one thread/process at a time
            ...     if repository.is_available(room_id, start, end):
            ...         repository.save(new_reservation)
        """
        pass

    @abstractmethod
    def to_dto(self, reservation: Reservation) -> ReservationDTO:
        """Convert a Reservation ORM entity to ReservationDTO.

        Args:
            reservation: The Reservation ORM entity to convert.

        Returns:
            A ReservationDTO instance with data from the Reservation entity.
        """
        pass

    @abstractmethod
    def get_dto(self, reservation_id: str) -> ReservationDTO | None:
        """Retrieve a reservation by ID as ReservationDTO.

        Args:
            reservation_id: The unique identifier of the reservation.

        Returns:
            The ReservationDTO if found, None otherwise.
        """
        pass

    @abstractmethod
    def get_all_dto(self, active_only: bool = True) -> list[ReservationDTO]:
        """Retrieve all reservations as ReservationDTOs.

        Args:
            active_only: If True, only return confirmed reservations.
                Defaults to True.

        Returns:
            List of ReservationDTOs for all reservations.
        """
        pass

    @abstractmethod
    def get_all_dto_paginated(
        self,
        page: int,
        page_size: int,
        active_only: bool = True,
    ) -> PaginatedResult[ReservationDTO]:
        """Retrieve all reservations as ReservationDTOs with pagination.

        Args:
            page: Page number (1-indexed).
            page_size: Number of items per page.
            active_only: If True, only return confirmed reservations.
                Defaults to True.

        Returns:
            Paginated result containing ReservationDTOs for the requested page.
        """
        pass

    @abstractmethod
    def get_by_room_dto(
        self,
        room_id: str,
        active_only: bool = True,
    ) -> list[ReservationDTO]:
        """Get reservations for a room as ReservationDTOs.

        Args:
            room_id: The room identifier to search for.
            active_only: If True, only return confirmed reservations.
                Defaults to True.

        Returns:
            List of ReservationDTOs for the room.
        """
        pass

    @abstractmethod
    def get_by_user_dto(
        self,
        user_id: str,
        active_only: bool = True,
    ) -> list[ReservationDTO]:
        """Get reservations for a user as ReservationDTOs.

        Args:
            user_id: The user identifier to search for.
            active_only: If True, only return confirmed reservations.
                Defaults to True.

        Returns:
            List of ReservationDTOs for the user.
        """
        pass
