"""SQLite implementation of ReservationRepository.

This module provides the concrete SQLite implementation of the
ReservationRepository abstract base class, using SQLModel for ORM operations.
It includes concurrency control through exclusive transactions.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from datetime import datetime

from sqlalchemy import select
from sqlmodel import Session

from infrastructure.pagination import PaginatedResult
from models import Reservation
from models.exceptions import RoomReservationError
from models.schemas import ReservationDTO
from repositories.base import ReservationRepository


class SQLiteReservationRepository(ReservationRepository):
    """SQLite implementation of ReservationRepository using SQLModel.

    This repository provides CRUD operations for Reservation entities using
    SQLite as the underlying storage. It includes exclusive transaction
    support to prevent race conditions during concurrent bookings.

    Attributes:
        _session: The SQLModel Session for database operations.

    Example:
        >>> from sqlmodel import create_engine, Session
        >>> engine = create_engine("sqlite:///rooms.db")
        >>> session = Session(engine)
        >>> repo = SQLiteReservationRepository(session)
        >>> # Use exclusive transaction for bookings
        >>> with repo.exclusive_transaction():
        ...     repo.save(new_reservation)
    """

    def __init__(self, session: Session) -> None:
        """Initialize the repository with a database session.

        Args:
            session: The SQLModel Session for database operations.
        """
        self._session = session

    def get(self, reservation_id: str) -> Reservation | None:
        """Retrieve a reservation by its unique identifier.

        Args:
            reservation_id: The unique identifier of the reservation.

        Returns:
            The Reservation if found, None otherwise.

        Example:
            >>> reservation = repo.get("res-001")
            >>> if reservation:
            ...     print(reservation.title)
        """
        return self._session.get(Reservation, reservation_id)

    def get_all(self) -> list[Reservation]:
        """Retrieve all reservations.

        Returns:
            List of all reservations in the system.

        Example:
            >>> all_reservations = repo.get_all()
        """
        statement = select(Reservation)
        results = self._session.exec(statement)
        return list(results.scalars().all())

    def save(self, reservation: Reservation) -> Reservation:
        """Save or update a reservation.

        If the reservation exists (based on id), it will be updated.
        If it doesn't exist, a new reservation will be created.

        Args:
            reservation: The reservation to save.

        Returns:
            The saved reservation with updated timestamps.

        Example:
            >>> reservation = Reservation(
            ...     id="new-res",
            ...     room_id="room-001",
            ...     user_id="user-001",
            ...     title="Meeting",
            ...     start_time=datetime(2024, 1, 15, 9, 0),
            ...     end_time=datetime(2024, 1, 15, 10, 0),
            ... )
            >>> saved = repo.save(reservation)
        """
        reservation.updated_at = datetime.now()
        self._session.add(reservation)
        self._session.commit()
        self._session.refresh(reservation)
        # Expunge the object so it can be used after the session is closed
        self._session.expunge(reservation)
        return reservation

    def delete(self, reservation_id: str) -> bool:
        """Delete a reservation by its identifier.

        This performs a hard delete, permanently removing the reservation
        from the database.

        Args:
            reservation_id: The unique identifier of the reservation to delete.

        Returns:
            True if the reservation was deleted, False if not found.

        Example:
            >>> deleted = repo.delete("res-001")
        """
        reservation = self._session.get(Reservation, reservation_id)
        if reservation is None:
            return False

        self._session.delete(reservation)
        self._session.commit()
        return True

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
            List of reservations for the room, ordered by start time.

        Example:
            >>> # Get upcoming confirmed reservations
            >>> reservations = repo.find_by_room_id("room-001")
            >>> # Get all reservations including cancelled
            >>> all_res = repo.find_by_room_id("room-001", active_only=False)
        """
        statement = (
            select(Reservation)
            .where(Reservation.room_id == room_id)
            .order_by(Reservation.start_time)
        )

        if active_only:
            statement = statement.where(Reservation.status == "confirmed")

        results = self._session.exec(statement)
        return list(results.scalars().all())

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
        # Get all reservations for room
        all_reservations = self.find_by_room_id(room_id, active_only=active_only)

        # Calculate pagination
        total = len(all_reservations)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        page_items = all_reservations[start_idx:end_idx]

        return PaginatedResult[Reservation](
            items=page_items,
            total=total,
            page=page,
            page_size=page_size,
        )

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
            List of reservations for the user, ordered by start time.

        Example:
            >>> # Get user's upcoming reservations
            >>> my_reservations = repo.find_by_user_id("user-001")
        """
        statement = (
            select(Reservation)
            .where(Reservation.user_id == user_id)
            .order_by(Reservation.start_time)
        )

        if active_only:
            statement = statement.where(Reservation.status == "confirmed")

        results = self._session.exec(statement)
        return list(results.scalars().all())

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
        all_reservations = self.get_all()

        if active_only:
            all_reservations = [r for r in all_reservations if r.status == "confirmed"]

        # Explicit ordering by start_time (ascending) for consistent pagination
        all_reservations = sorted(all_reservations, key=lambda r: r.start_time)

        total = len(all_reservations)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        page_items = all_reservations[start_idx:end_idx]

        return PaginatedResult[Reservation](
            items=page_items,
            total=total,
            page=page,
            page_size=page_size,
        )

    def find_by_user_id_paginated(
        self,
        user_id: str,
        page: int,
        page_size: int,
        active_only: bool = True,
    ) -> PaginatedResult[Reservation]:
        """Get user reservations with pagination.

        Args:
            user_id: The user identifier to search for.
            page: Page number (1-indexed).
            page_size: Number of items per page.
            active_only: If True, only return confirmed reservations.

        Returns:
            Paginated result containing reservations for the user.
        """
        all_user_reservations = self.find_by_user_id(user_id, active_only=active_only)

        # Explicit ordering by start_time (ascending) for consistent pagination
        all_user_reservations = sorted(
            all_user_reservations, key=lambda r: r.start_time
        )

        total = len(all_user_reservations)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        page_items = all_user_reservations[start_idx:end_idx]

        return PaginatedResult[Reservation](
            items=page_items,
            total=total,
            page=page,
            page_size=page_size,
        )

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

        Raises:
            ValueError: If start_time is not before end_time.

        Example:
            >>> # Check for conflicts
            >>> conflicts = repo.find_by_room_and_timerange(
            ...     room_id="room-001",
            ...     start_time=datetime(2024, 1, 15, 9, 0),
            ...     end_time=datetime(2024, 1, 15, 10, 0),
            ... )
            >>> if conflicts:
            ...     print("Time slot is not available")
        """
        # Validate time range order
        if start_time >= end_time:
            raise ValueError(
                f"Invalid time range: start_time ({start_time}) "
                f"must be before end_time ({end_time})"
            )

        # Find overlapping reservations
        # Overlap condition: (reservation.start_time < end_time)
        #                    AND (reservation.end_time > start_time)
        statement = select(Reservation).where(
            Reservation.room_id == room_id,
            Reservation.start_time < end_time,
            Reservation.end_time > start_time,
        )

        if active_only:
            statement = statement.where(Reservation.status == "confirmed")

        results = self._session.exec(statement)
        return list(results.scalars().all())

    @contextmanager
    def exclusive_transaction(self) -> Generator[None, None, None]:
        """Context manager for exclusive database access using file-based locking.

        Uses file-based locking to serialize access to the reservation system.
        This ensures thread-safe exclusive access even when using connection pools
        like StaticPool that share a single connection across threads.

        NOTE: Retry logic is at the SERVICE layer via @retry_on_locked decorator,
        not here. This method only handles the exclusive transaction.

        Yields:
            None

        Raises:
            RoomReservationError: If the database is locked (concurrent access)
        """
        import fcntl
        from pathlib import Path

        lock_file_path = Path("/tmp/reservation_service_lock.lock")
        lock_file_path.parent.mkdir(parents=True, exist_ok=True)

        with lock_file_path.open("w") as lock_file_handle:
            fcntl.flock(
                lock_file_handle.fileno(), fcntl.LOCK_EX
            )  # Blocks until acquired
            try:
                yield

                # Commit on success
                self._session.commit()

            except Exception as e:
                # Rollback on any error
                self._session.rollback()

                # Convert database locked error to RoomReservationError
                if (
                    isinstance(e, sqlite3.OperationalError)
                    and "locked" in str(e).lower()
                ):
                    raise RoomReservationError(
                        "The system is busy. Please try again in a few moments."
                    ) from e

                raise

            finally:
                fcntl.flock(lock_file_handle.fileno(), fcntl.LOCK_UN)

    def has_active_reservations(self, room_id: str) -> bool:
        """Check if a room has any active (confirmed, future-ending) reservations.

        This method is useful when considering room deletion or status
        changes to ensure the operation won't orphan existing reservations.

        Args:
            room_id: The unique identifier of the room to check.

        Returns:
            True if the room has at least one confirmed reservation
            with end_time in the future, False otherwise.

        Example:
            >>> if repository.has_active_reservations("room-001"):
            ...     print("Cannot delete room - has active reservations")
        """
        now = datetime.now()
        statement = (
            select(Reservation)
            .where(
                Reservation.room_id == room_id,
                Reservation.status == "confirmed",
                Reservation.end_time > now,
            )
            .limit(1)
        )

        results = self._session.exec(statement)
        return results.first() is not None

    def to_dto(self, reservation: Reservation) -> ReservationDTO:
        """Convert a Reservation ORM entity to ReservationDTO.

        Args:
            reservation: The Reservation ORM entity to convert.

        Returns:
            A ReservationDTO instance with data from the Reservation entity.
        """
        return ReservationDTO.from_orm(reservation)

    def get_dto(self, reservation_id: str) -> ReservationDTO | None:
        """Retrieve a reservation by ID as ReservationDTO.

        Args:
            reservation_id: The unique identifier of the reservation.

        Returns:
            The ReservationDTO if found, None otherwise.
        """
        reservation = self.get(reservation_id)
        return self.to_dto(reservation) if reservation else None

    def get_all_dto(self, active_only: bool = True) -> list[ReservationDTO]:
        """Retrieve all reservations as ReservationDTOs.

        Args:
            active_only: If True, only return confirmed reservations.
                Defaults to True.

        Returns:
            List of ReservationDTOs for all reservations.
        """
        reservations = self.get_all()
        if active_only:
            reservations = [r for r in reservations if r.status == "confirmed"]
        return [self.to_dto(r) for r in reservations]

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
        result = self.get_all_paginated(page, page_size, active_only)
        return PaginatedResult[ReservationDTO](
            items=[self.to_dto(r) for r in result.items],
            total=result.total,
            page=result.page,
            page_size=result.page_size,
        )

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
        reservations = self.find_by_room_id(room_id, active_only=active_only)
        return [self.to_dto(r) for r in reservations]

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
        reservations = self.find_by_user_id(user_id, active_only=active_only)
        return [self.to_dto(r) for r in reservations]
