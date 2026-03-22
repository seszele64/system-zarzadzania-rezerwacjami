"""Unit tests for RoomRepository implementations.

This module contains unit tests for both the abstract base class interface
and the concrete SQLite implementation of RoomRepository.
"""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlmodel import Session, SQLModel

from models import Room, RoomStatus
from models.exceptions import RoomReservationError
from repositories import SQLiteRoomRepository
from repositories.base import RoomRepository


class TestRoomRepositoryInterface:
    """Tests for the abstract RoomRepository interface."""

    def test_room_repository_is_abstract(self) -> None:
        """Test that RoomRepository cannot be instantiated directly."""
        with pytest.raises(TypeError):
            RoomRepository()  # type: ignore[abstract]

    def test_room_repository_defines_required_methods(self) -> None:
        """Test that RoomRepository defines all required abstract methods."""
        abstract_methods = RoomRepository.__abstractmethods__

        assert "get" in abstract_methods
        assert "get_all" in abstract_methods
        assert "save" in abstract_methods
        assert "delete" in abstract_methods
        assert "get_by_name" in abstract_methods
        assert "filter_by_location" in abstract_methods
        assert "filter_by_status" in abstract_methods


class TestSQLiteRoomRepository:
    """Tests for SQLiteRoomRepository implementation."""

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
        """Create a SQLiteRoomRepository instance."""
        return SQLiteRoomRepository(session)

    @pytest.fixture
    def sample_room(self) -> Room:
        """Create a sample room for testing."""
        return Room(
            id="room-001",
            name="Conference Room A",
            capacity=10,
            location="Floor 1",
            amenities=["projector", "whiteboard"],
        )

    def test_get_existing_room(self, repository, sample_room, session) -> None:
        """Test retrieving an existing room."""
        session.add(sample_room)
        session.commit()

        result = repository.get("room-001")

        assert result is not None
        assert result.id == "room-001"
        assert result.name == "Conference Room A"

    def test_get_nonexistent_room(self, repository) -> None:
        """Test retrieving a room that doesn't exist."""
        result = repository.get("nonexistent-room")
        assert result is None

    def test_save_new_room(self, repository, sample_room) -> None:
        """Test saving a new room."""
        saved = repository.save(sample_room)

        assert saved.id == "room-001"
        assert saved.version == 1
        assert saved.created_at is not None
        assert saved.updated_at is not None

        # Verify it was persisted
        result = repository.get("room-001")
        assert result is not None
        assert result.name == "Conference Room A"

    def test_save_existing_room_updates_version(
        self,
        repository,
        sample_room,
        session,
    ) -> None:
        """Test that saving an existing room increments version."""
        # First save
        repository.save(sample_room)

        # Retrieve and modify
        room = repository.get("room-001")
        room.name = "Updated Room Name"

        # Second save
        updated = repository.save(room)

        assert updated.version == 2
        assert updated.name == "Updated Room Name"

    def test_save_with_optimistic_lock_failure(
        self,
        repository,
        sample_room,
        session,
    ) -> None:
        """Test that saving with stale version raises error."""
        # First save
        repository.save(sample_room)

        # Simulate concurrent modification by changing version
        room_copy = Room(
            id="room-001",
            name="Another Update",
            capacity=10,
            location="Floor 1",
            version=1,  # Stale version
        )

        # Another session updates the room
        room_in_db = repository.get("room-001")
        room_in_db.name = "First Update"
        repository.save(room_in_db)  # Version becomes 2

        # Try to save with stale version
        with pytest.raises(RoomReservationError) as exc_info:
            repository.save(room_copy)

        assert "modified by another user" in str(exc_info.value)

    def test_get_all_returns_only_active_by_default(
        self,
        repository,
        session,
    ) -> None:
        """Test that get_all returns only active rooms by default."""
        # Create rooms with different statuses
        active_room = Room(
            id="room-active",
            name="Active Room",
            capacity=5,
            location="Floor 1",
            status=RoomStatus.ACTIVE,
        )
        inactive_room = Room(
            id="room-inactive",
            name="Inactive Room",
            capacity=5,
            location="Floor 1",
            status=RoomStatus.INACTIVE,
        )
        maintenance_room = Room(
            id="room-maintenance",
            name="Maintenance Room",
            capacity=5,
            location="Floor 1",
            status=RoomStatus.MAINTENANCE,
        )

        session.add_all([active_room, inactive_room, maintenance_room])
        session.commit()

        # Get only active rooms
        results = repository.get_all(include_inactive=False)

        assert len(results) == 1
        assert results[0].id == "room-active"

    def test_get_all_include_inactive(self, repository, session) -> None:
        """Test that get_all can include inactive rooms."""
        active_room = Room(
            id="room-active",
            name="Active Room",
            capacity=5,
            location="Floor 1",
            status=RoomStatus.ACTIVE,
        )
        inactive_room = Room(
            id="room-inactive",
            name="Inactive Room",
            capacity=5,
            location="Floor 1",
            status=RoomStatus.INACTIVE,
        )

        session.add_all([active_room, inactive_room])
        session.commit()

        results = repository.get_all(include_inactive=True)

        assert len(results) == 2

    def test_delete_soft_deletes_room(self, repository, sample_room, session) -> None:
        """Test that delete performs soft delete."""
        session.add(sample_room)
        session.commit()

        result = repository.delete("room-001")

        assert result is True

        # Room should still exist but be inactive
        room = repository.get("room-001")
        assert room is not None
        assert room.status == RoomStatus.INACTIVE

    def test_delete_nonexistent_room(self, repository) -> None:
        """Test deleting a room that doesn't exist."""
        result = repository.delete("nonexistent-room")
        assert result is False

    def test_get_by_name_existing(self, repository, sample_room, session) -> None:
        """Test finding a room by name."""
        session.add(sample_room)
        session.commit()

        result = repository.get_by_name("Conference Room A")

        assert result is not None
        assert result.id == "room-001"

    def test_get_by_name_case_insensitive(
        self, repository, sample_room, session
    ) -> None:
        """Test finding a room by name with different case."""
        session.add(sample_room)
        session.commit()

        # Test uppercase
        result_upper = repository.get_by_name("CONFERENCE ROOM A")
        assert result_upper is not None
        assert result_upper.id == "room-001"

        # Test lowercase
        result_lower = repository.get_by_name("conference room a")
        assert result_lower is not None
        assert result_lower.id == "room-001"

        # Test mixed case
        result_mixed = repository.get_by_name("CoNfErEnCe RoOm A")
        assert result_mixed is not None
        assert result_mixed.id == "room-001"

    def test_get_by_name_nonexistent(self, repository) -> None:
        """Test finding a room by name that doesn't exist."""
        result = repository.get_by_name("Nonexistent Room")
        assert result is None

    def test_exists_by_name_exact_match(self, repository, sample_room, session) -> None:
        """Test exists_by_name with exact match."""
        session.add(sample_room)
        session.commit()

        result = repository.exists_by_name("Conference Room A")

        assert result is True

    def test_exists_by_name_case_insensitive_match(
        self,
        repository,
        sample_room,
        session,
    ) -> None:
        """Test exists_by_name with case-insensitive match."""
        session.add(sample_room)
        session.commit()

        # Test uppercase
        result_upper = repository.exists_by_name("CONFERENCE ROOM A")
        assert result_upper is True

        # Test lowercase
        result_lower = repository.exists_by_name("conference room a")
        assert result_lower is True

        # Test mixed case
        result_mixed = repository.exists_by_name("CoNfErEnCe RoOm A")
        assert result_mixed is True

    def test_exists_by_name_nonexistent(self, repository) -> None:
        """Test exists_by_name when room doesn't exist."""
        result = repository.exists_by_name("Nonexistent Room")
        assert result is False

    def test_exists_by_name_with_exclude_id(
        self,
        repository,
        sample_room,
        session,
    ) -> None:
        """Test exists_by_name with exclude_id parameter."""
        session.add(sample_room)
        session.commit()

        # Excluding the room itself should return False
        result = repository.exists_by_name(
            "Conference Room A",
            exclude_id="room-001",
        )
        assert result is False

        # Excluding a different room should return True
        result = repository.exists_by_name(
            "Conference Room A",
            exclude_id="room-002",
        )
        assert result is True

    def test_exists_by_name_with_exclude_id_case_insensitive(
        self,
        repository,
        sample_room,
        session,
    ) -> None:
        """Test exists_by_name with exclude_id and case-insensitive match."""
        session.add(sample_room)
        session.commit()

        # Excluding with different case should also work
        result = repository.exists_by_name(
            "CONFERENCE ROOM A",
            exclude_id="room-001",
        )
        assert result is False

    def test_filter_by_location(self, repository, session) -> None:
        """Test filtering rooms by location."""
        room1 = Room(
            id="room-f1",
            name="Room 1",
            capacity=5,
            location="Floor 1, Building A",
        )
        room2 = Room(
            id="room-f2",
            name="Room 2",
            capacity=5,
            location="Floor 2, Building A",
        )
        room3 = Room(
            id="room-f1b",
            name="Room 3",
            capacity=5,
            location="Floor 1, Building B",
        )

        session.add_all([room1, room2, room3])
        session.commit()

        results = repository.filter_by_location("Floor 1")

        assert len(results) == 2
        assert {r.id for r in results} == {"room-f1", "room-f1b"}

    def test_filter_by_status(self, repository, session) -> None:
        """Test filtering rooms by status."""
        active_room = Room(
            id="room-active",
            name="Active Room",
            capacity=5,
            location="Floor 1",
            status=RoomStatus.ACTIVE,
        )
        maintenance_room = Room(
            id="room-maint",
            name="Maintenance Room",
            capacity=5,
            location="Floor 1",
            status=RoomStatus.MAINTENANCE,
        )

        session.add_all([active_room, maintenance_room])
        session.commit()

        results = repository.filter_by_status("maintenance")

        assert len(results) == 1
        assert results[0].id == "room-maint"

    def test_filter_by_status_invalid(self, repository) -> None:
        """Test filtering rooms by invalid status returns empty list."""
        results = repository.filter_by_status("invalid-status")
        assert results == []


class TestSQLiteRoomRepositoryEdgeCases:
    """Edge case tests for SQLiteRoomRepository."""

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
        """Create a SQLiteRoomRepository instance."""
        return SQLiteRoomRepository(session)

    def test_empty_repository(self, repository) -> None:
        """Test operations on empty repository."""
        assert repository.get_all() == []
        assert repository.get("any-id") is None
        assert repository.get_by_name("any-name") is None
        assert repository.filter_by_location("any-location") == []

    def test_room_with_all_amenities(self, repository) -> None:
        """Test saving room with amenities list."""
        room = Room(
            id="room-full",
            name="Full Featured Room",
            capacity=20,
            location="Floor 3",
            amenities=["projector", "whiteboard", "video", "phone", "ac"],
        )

        repository.save(room)
        retrieved = repository.get("room-full")

        assert retrieved is not None
        assert len(retrieved.amenities) == 5
        assert "projector" in retrieved.amenities

    def test_room_name_validation_still_applies(self, repository) -> None:
        """Test that model validation is still applied."""
        room = Room(
            id="room-test",
            name="  Room with whitespace  ",  # Should be trimmed by validator
            capacity=5,
            location="Floor 1",
        )

        saved = repository.save(room)

        # The validator should have trimmed the name
        assert saved.name == "Room with whitespace"
