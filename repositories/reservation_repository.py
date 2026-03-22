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

from sqlalchemy import select, text
from sqlmodel import Session

from infrastructure.pagination import PaginatedResult
from models import Reservation
from models.exceptions import RoomReservationError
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
        """Acquire exclusive lock using SQLite BEGIN EXCLUSIVE transaction.

        Per ADR-0005, this uses database-level locking instead of
        threading.Lock() to ensure exclusive access across both
        threads and processes.

        Note: Retry logic with exponential backoff is not implemented in this
        method. If the database returns a "locked" error, this method raises
        RoomReservationError immediately. Callers should implement retry
        logic with exponential backoff at a higher level, or this can be
        enhanced in a future iteration to include built-in retries.

        Yields:
            None: The transaction context.

        Raises:
            RoomReservationError: If the database lock cannot be acquired
                due to high contention (database is locked).

        Example:
            >>> # Use within service layer for atomic check-and-create
            >>> with repository.exclusive_transaction():
            ...     # Critical section - only one thread/process at a time
            ...     conflicts = repository.find_by_room_and_timerange(
            ...         room_id, start_time, end_time
            ...     )
            ...     if not conflicts:
            ...         repository.save(new_reservation)
        """
        # Rollback any existing transaction state
        self._session.rollback()

        # Get the raw connection to execute raw SQL
        connection = self._session.connection()

        try:
            # Execute BEGIN EXCLUSIVE to acquire exclusive lock
            # This blocks other writers until we commit/rollback
            connection.execute(text("BEGIN EXCLUSIVE"))

            yield

            # Commit on success
            self._session.commit()

        except sqlite3.OperationalError as e:
            self._session.rollback()
            if "database is locked" in str(e).lower():
                raise RoomReservationError(
                    "The system is busy. Please try again in a few moments."
                ) from e
            raise

        except Exception:
            self._session.rollback()
            raise
