"""Unit tests for ReservationRepository implementations.

This module contains unit tests for both the abstract base class interface
and the concrete SQLite implementation of ReservationRepository.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from unittest.mock import patch

import pytest
from sqlalchemy import create_engine
from sqlmodel import Session, SQLModel

from models import Reservation, Room
from models.exceptions import RoomReservationError
from repositories import SQLiteReservationRepository
from repositories.base import ReservationRepository


class TestReservationRepositoryInterface:
    """Tests for the abstract ReservationRepository interface."""

    def test_reservation_repository_is_abstract(self) -> None:
        """Test that ReservationRepository cannot be instantiated directly."""
        with pytest.raises(TypeError):
            ReservationRepository()  # type: ignore[abstract]

    def test_reservation_repository_defines_required_methods(self) -> None:
        """Test that ReservationRepository defines all required abstract methods."""
        abstract_methods = ReservationRepository.__abstractmethods__

        assert "get" in abstract_methods
        assert "get_all" in abstract_methods
        assert "save" in abstract_methods
        assert "delete" in abstract_methods
        assert "find_by_room_id" in abstract_methods
        assert "find_by_user_id" in abstract_methods
        assert "find_by_room_and_timerange" in abstract_methods
        assert "exclusive_transaction" in abstract_methods


class TestSQLiteReservationRepository:
    """Tests for SQLiteReservationRepository implementation."""

    @pytest.fixture
    def engine(self):
        """Create an in-memory SQLite engine for testing."""
        engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            echo=False,
        )
        SQLModel.metadata.create_all(engine)
        return engine

    @pytest.fixture
    def session(self, engine):
        """Create a session for testing."""
        with Session(engine) as session:
            yield session

    @pytest.fixture
    def repository(self, session):
        """Create a SQLiteReservationRepository instance."""
        return SQLiteReservationRepository(session)

    @pytest.fixture
    def sample_room(self, session) -> Room:
        """Create and persist a sample room."""
        room = Room(
            id="room-001",
            name="Conference Room A",
            capacity=10,
            location="Floor 1",
        )
        session.add(room)
        session.commit()
        return room

    @pytest.fixture
    def sample_reservation(self, sample_room) -> Reservation:
        """Create a sample reservation."""
        return Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Team Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
            status="confirmed",
        )

    def test_get_existing_reservation(
        self,
        repository,
        sample_reservation,
        session,
    ) -> None:
        """Test retrieving an existing reservation."""
        session.add(sample_reservation)
        session.commit()

        result = repository.get("res-001")

        assert result is not None
        assert result.id == "res-001"
        assert result.title == "Team Meeting"

    def test_get_nonexistent_reservation(self, repository) -> None:
        """Test retrieving a reservation that doesn't exist."""
        result = repository.get("nonexistent-reservation")
        assert result is None

    def test_save_new_reservation(
        self,
        repository,
        sample_reservation,
    ) -> None:
        """Test saving a new reservation."""
        saved = repository.save(sample_reservation)

        assert saved.id == "res-001"
        assert saved.created_at is not None
        assert saved.updated_at is not None

        # Verify it was persisted
        result = repository.get("res-001")
        assert result is not None
        assert result.title == "Team Meeting"

    def test_save_updates_timestamp(
        self, repository, sample_reservation, session
    ) -> None:
        """Test that save updates the updated_at timestamp."""
        # First save
        repository.save(sample_reservation)

        # Wait a moment to ensure timestamp changes
        import time

        time.sleep(0.01)

        # Retrieve and modify
        reservation = repository.get("res-001")
        original_updated_at = reservation.updated_at
        reservation.title = "Updated Title"

        # Second save
        updated = repository.save(reservation)

        assert updated.updated_at > original_updated_at

    def test_delete_existing_reservation(
        self,
        repository,
        sample_reservation,
        session,
    ) -> None:
        """Test deleting an existing reservation."""
        session.add(sample_reservation)
        session.commit()

        result = repository.delete("res-001")

        assert result is True
        assert repository.get("res-001") is None

    def test_delete_nonexistent_reservation(self, repository) -> None:
        """Test deleting a reservation that doesn't exist."""
        result = repository.delete("nonexistent-reservation")
        assert result is False

    def test_find_by_room_id_active_only(
        self,
        repository,
        sample_room,
        session,
    ) -> None:
        """Test finding reservations by room ID (active only)."""
        # Create reservations
        res1 = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Meeting 1",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
            status="confirmed",
        )
        res2 = Reservation(
            id="res-002",
            room_id="room-001",
            user_id="user-002",
            title="Meeting 2",
            start_time=datetime(2024, 1, 15, 11, 0),
            end_time=datetime(2024, 1, 15, 12, 0),
            status="cancelled",
        )

        session.add_all([res1, res2])
        session.commit()

        # Find active only
        results = repository.find_by_room_id("room-001", active_only=True)

        assert len(results) == 1
        assert results[0].id == "res-001"

    def test_find_by_room_id_include_cancelled(
        self,
        repository,
        sample_room,
        session,
    ) -> None:
        """Test finding all reservations by room ID including cancelled."""
        res1 = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Meeting 1",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
            status="confirmed",
        )
        res2 = Reservation(
            id="res-002",
            room_id="room-001",
            user_id="user-002",
            title="Meeting 2",
            start_time=datetime(2024, 1, 15, 11, 0),
            end_time=datetime(2024, 1, 15, 12, 0),
            status="cancelled",
        )

        session.add_all([res1, res2])
        session.commit()

        results = repository.find_by_room_id("room-001", active_only=False)

        assert len(results) == 2

    def test_find_by_room_id_orders_by_start_time(
        self,
        repository,
        sample_room,
        session,
    ) -> None:
        """Test that find_by_room_id returns results ordered by start time."""
        res1 = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Afternoon Meeting",
            start_time=datetime(2024, 1, 15, 14, 0),
            end_time=datetime(2024, 1, 15, 15, 0),
            status="confirmed",
        )
        res2 = Reservation(
            id="res-002",
            room_id="room-001",
            user_id="user-002",
            title="Morning Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
            status="confirmed",
        )

        session.add_all([res1, res2])
        session.commit()

        results = repository.find_by_room_id("room-001")

        assert len(results) == 2
        assert results[0].id == "res-002"  # Morning first
        assert results[1].id == "res-001"  # Afternoon second

    def test_find_by_user_id(self, repository, sample_room, session) -> None:
        """Test finding reservations by user ID."""
        res1 = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Meeting 1",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
            status="confirmed",
        )
        res2 = Reservation(
            id="res-002",
            room_id="room-001",
            user_id="user-002",
            title="Meeting 2",
            start_time=datetime(2024, 1, 15, 11, 0),
            end_time=datetime(2024, 1, 15, 12, 0),
            status="confirmed",
        )

        session.add_all([res1, res2])
        session.commit()

        results = repository.find_by_user_id("user-001")

        assert len(results) == 1
        assert results[0].id == "res-001"

    def test_find_by_room_and_timerange_no_overlap(
        self,
        repository,
        sample_room,
        session,
    ) -> None:
        """Test finding overlapping reservations when none exist."""
        # Existing reservation: 9:00 - 10:00
        existing = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
            status="confirmed",
        )
        session.add(existing)
        session.commit()

        # Check for 11:00 - 12:00 (no overlap)
        results = repository.find_by_room_and_timerange(
            room_id="room-001",
            start_time=datetime(2024, 1, 15, 11, 0),
            end_time=datetime(2024, 1, 15, 12, 0),
        )

        assert len(results) == 0

    def test_find_by_room_and_timerange_with_overlap(
        self,
        repository,
        sample_room,
        session,
    ) -> None:
        """Test finding overlapping reservations when overlap exists."""
        # Existing reservation: 9:00 - 10:00
        existing = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
            status="confirmed",
        )
        session.add(existing)
        session.commit()

        # Check for 9:30 - 10:30 (overlaps with existing)
        results = repository.find_by_room_and_timerange(
            room_id="room-001",
            start_time=datetime(2024, 1, 15, 9, 30),
            end_time=datetime(2024, 1, 15, 10, 30),
        )

        assert len(results) == 1
        assert results[0].id == "res-001"

    def test_find_by_room_and_timerange_multiple_overlaps(
        self,
        repository,
        sample_room,
        session,
    ) -> None:
        """Test finding multiple overlapping reservations."""
        # Two existing reservations that both overlap with query range
        res1 = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Morning Meeting",
            start_time=datetime(2024, 1, 15, 8, 0),
            end_time=datetime(2024, 1, 15, 9, 30),
            status="confirmed",
        )
        res2 = Reservation(
            id="res-002",
            room_id="room-001",
            user_id="user-002",
            title="Afternoon Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
            status="confirmed",
        )

        session.add_all([res1, res2])
        session.commit()

        # Check for 9:00 - 10:00 (overlaps with both)
        results = repository.find_by_room_and_timerange(
            room_id="room-001",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )

        assert len(results) == 2

    def test_find_by_room_and_timerange_excludes_cancelled(
        self,
        repository,
        sample_room,
        session,
    ) -> None:
        """Test that cancelled reservations are excluded from overlap check."""
        # Cancelled reservation: 9:00 - 10:00
        cancelled = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Cancelled Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
            status="cancelled",
        )
        session.add(cancelled)
        session.commit()

        # Check for 9:30 - 10:30
        results = repository.find_by_room_and_timerange(
            room_id="room-001",
            start_time=datetime(2024, 1, 15, 9, 30),
            end_time=datetime(2024, 1, 15, 10, 30),
        )

        # Cancelled reservation should not appear
        assert len(results) == 0

    def test_find_by_room_and_timerange_includes_cancelled_when_requested(
        self,
        repository,
        sample_room,
        session,
    ) -> None:
        """Test that cancelled reservations can be included when requested."""
        cancelled = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Cancelled Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
            status="cancelled",
        )
        session.add(cancelled)
        session.commit()

        results = repository.find_by_room_and_timerange(
            room_id="room-001",
            start_time=datetime(2024, 1, 15, 9, 30),
            end_time=datetime(2024, 1, 15, 10, 30),
            active_only=False,
        )

        assert len(results) == 1


class TestSQLiteReservationRepositoryExclusiveTransaction:
    """Tests for exclusive transaction functionality."""

    @pytest.fixture
    def engine(self):
        """Create an in-memory SQLite engine for testing."""
        engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            echo=False,
        )
        SQLModel.metadata.create_all(engine)
        return engine

    @pytest.fixture
    def session(self, engine):
        """Create a session for testing."""
        with Session(engine) as session:
            yield session

    @pytest.fixture
    def repository(self, session):
        """Create a SQLiteReservationRepository instance."""
        return SQLiteReservationRepository(session)

    def test_exclusive_transaction_commits_on_success(self, repository) -> None:
        """Test that exclusive transaction commits when no exception."""
        reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Test",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )

        with repository.exclusive_transaction():
            repository.save(reservation)

        # Verify it was committed
        result = repository.get("res-001")
        assert result is not None

    def test_exclusive_transaction_rollbacks_on_error(self, repository) -> None:
        """Test that exclusive transaction rolls back on exception."""
        reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Test",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )

        with pytest.raises(ValueError), repository.exclusive_transaction():
            # Add to session without committing (commit happens on exit)
            repository._session.add(reservation)
            raise ValueError("Intentional error")

        # Verify it was rolled back
        result = repository.get("res-001")
        assert result is None

    def test_exclusive_transaction_is_context_manager(self, repository) -> None:
        """Test that exclusive_transaction returns a proper context manager."""
        # Should be usable as a context manager
        with repository.exclusive_transaction():
            pass  # Just test the context manager interface

    def test_exclusive_transaction_handles_database_locked(
        self,
        repository,
        session,
    ) -> None:
        """Test that database locked error is converted to RoomReservationError."""
        # Mock the OperationalError to be raised during session.commit()
        # The exclusive_transaction will call commit() when exiting the context
        error = sqlite3.OperationalError("database is locked")

        with (
            patch.object(
                session,
                "commit",
                side_effect=error,
            ),
            pytest.raises(RoomReservationError) as exc_info,
            repository.exclusive_transaction(),
        ):
            pass  # The error will be raised during commit on exit

        assert "system is busy" in str(exc_info.value).lower()


class TestSQLiteReservationRepositoryEdgeCases:
    """Edge case tests for SQLiteReservationRepository."""

    @pytest.fixture
    def engine(self):
        """Create an in-memory SQLite engine for testing."""
        engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            echo=False,
        )
        SQLModel.metadata.create_all(engine)
        return engine

    @pytest.fixture
    def session(self, engine):
        """Create a session for testing."""
        with Session(engine) as session:
            yield session

    @pytest.fixture
    def repository(self, session):
        """Create a SQLiteReservationRepository instance."""
        return SQLiteReservationRepository(session)

    @pytest.fixture
    def sample_room(self, session) -> Room:
        """Create and persist a sample room."""
        room = Room(
            id="room-001",
            name="Conference Room A",
            capacity=10,
            location="Floor 1",
        )
        session.add(room)
        session.commit()
        return room

    def test_empty_repository(self, repository) -> None:
        """Test operations on empty repository."""
        assert repository.get_all() == []
        assert repository.get("any-id") is None
        assert repository.find_by_room_id("any-room") == []
        assert repository.find_by_user_id("any-user") == []
        assert (
            repository.find_by_room_and_timerange(
                "any-room",
                datetime(2024, 1, 15, 9, 0),
                datetime(2024, 1, 15, 10, 0),
            )
            == []
        )

    def test_overlapping_with_exact_boundary(
        self, repository, sample_room, session
    ) -> None:
        """Test that exact boundary times don't overlap."""
        # Reservation: 9:00 - 10:00
        existing = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
            status="confirmed",
        )
        session.add(existing)
        session.commit()

        # Query: 10:00 - 11:00 (exact boundary, should not overlap)
        results = repository.find_by_room_and_timerange(
            room_id="room-001",
            start_time=datetime(2024, 1, 15, 10, 0),
            end_time=datetime(2024, 1, 15, 11, 0),
        )

        assert len(results) == 0

    def test_overlapping_with_fully_contained(
        self, repository, sample_room, session
    ) -> None:
        """Test finding reservation that fully contains query range."""
        # Reservation: 9:00 - 12:00
        existing = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Long Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 12, 0),
            status="confirmed",
        )
        session.add(existing)
        session.commit()

        # Query: 10:00 - 11:00 (fully contained, should overlap)
        results = repository.find_by_room_and_timerange(
            room_id="room-001",
            start_time=datetime(2024, 1, 15, 10, 0),
            end_time=datetime(2024, 1, 15, 11, 0),
        )

        assert len(results) == 1

    def test_find_by_room_id_no_reservations(self, repository) -> None:
        """Test find_by_room_id when room has no reservations."""
        results = repository.find_by_room_id("room-with-no-reservations")
        assert results == []

    def test_find_by_room_and_timerange_rejects_equal_times(
        self, repository, sample_room
    ) -> None:
        """Repository should reject equal start and end times."""
        start = datetime(2024, 1, 15, 10, 0)
        end = datetime(2024, 1, 15, 10, 0)  # Same as start

        with pytest.raises(ValueError) as exc_info:
            repository.find_by_room_and_timerange(
                room_id="room-001",
                start_time=start,
                end_time=end,
            )

        assert "Invalid time range" in str(exc_info.value)

    def test_find_by_room_and_timerange_rejects_inverted_times(
        self, repository, sample_room
    ) -> None:
        """Repository should reject inverted time ranges."""
        start = datetime(2024, 1, 15, 14, 0)  # 2:00 PM
        end = datetime(2024, 1, 15, 10, 0)  # 10:00 AM (before start)

        with pytest.raises(ValueError) as exc_info:
            repository.find_by_room_and_timerange(
                room_id="room-001",
                start_time=start,
                end_time=end,
            )

        assert "must be before" in str(exc_info.value)

    def test_find_by_room_and_timerange_accepts_valid_range(
        self, repository, sample_room
    ) -> None:
        """Repository should accept valid time ranges."""
        start = datetime(2024, 1, 15, 10, 0)
        end = datetime(2024, 1, 15, 14, 0)

        # Should not raise
        result = repository.find_by_room_and_timerange(
            room_id=sample_room.id,
            start_time=start,
            end_time=end,
        )
        assert isinstance(result, list)
