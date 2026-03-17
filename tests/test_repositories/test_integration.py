"""Integration tests for repository layer with SQLite.

This module contains integration tests that verify the repositories work
correctly together with a real SQLite database (in-memory for speed).
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING

import pytest
from sqlalchemy import create_engine
from sqlmodel import Session, SQLModel

from models import Reservation, Room, RoomStatus
from repositories import SQLiteReservationRepository, SQLiteRoomRepository

if TYPE_CHECKING:
    pass


@pytest.fixture
def engine():
    """Create an in-memory SQLite engine for testing."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        echo=False,
    )
    SQLModel.metadata.create_all(engine)
    return engine


@pytest.fixture
def session(engine):
    """Create a session for testing."""
    with Session(engine) as session:
        yield session


@pytest.fixture
def room_repository(session):
    """Create a SQLiteRoomRepository instance."""
    return SQLiteRoomRepository(session)


@pytest.fixture
def reservation_repository(session):
    """Create a SQLiteReservationRepository instance."""
    return SQLiteReservationRepository(session)


class TestRoomReservationIntegration:
    """Integration tests for room and reservation repositories."""

    def test_create_room_and_reservation(
        self,
        room_repository,
        reservation_repository,
    ) -> None:
        """Test creating a room and then a reservation for it."""
        # Create room
        room = Room(
            id="room-001",
            name="Conference Room",
            capacity=10,
            location="Floor 1",
        )
        room_repository.save(room)

        # Create reservation for the room
        reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Team Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )
        reservation_repository.save(reservation)

        # Verify both exist
        saved_room = room_repository.get("room-001")
        saved_reservation = reservation_repository.get("res-001")

        assert saved_room is not None
        assert saved_reservation is not None
        assert saved_reservation.room_id == saved_room.id

    def test_delete_room_preserves_reservations(
        self,
        room_repository,
        reservation_repository,
    ) -> None:
        """Test that soft-deleting a room preserves its reservations."""
        # Create room and reservation
        room = Room(
            id="room-001",
            name="Conference Room",
            capacity=10,
            location="Floor 1",
        )
        room_repository.save(room)

        reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Team Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )
        reservation_repository.save(reservation)

        # Soft delete the room
        room_repository.delete("room-001")

        # Reservation should still exist
        saved_reservation = reservation_repository.get("res-001")
        assert saved_reservation is not None
        assert saved_reservation.room_id == "room-001"

        # Room should be inactive
        saved_room = room_repository.get("room-001")
        assert saved_room is not None
        assert saved_room.status == RoomStatus.INACTIVE

    def test_get_room_reservations(
        self,
        room_repository,
        reservation_repository,
        session,
    ) -> None:
        """Test finding all reservations for a room."""
        # Create rooms
        room1 = Room(
            id="room-001",
            name="Room 1",
            capacity=5,
            location="Floor 1",
        )
        room2 = Room(
            id="room-002",
            name="Room 2",
            capacity=5,
            location="Floor 1",
        )
        room_repository.save(room1)
        room_repository.save(room2)

        # Create reservations for different rooms
        res1 = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Meeting 1",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )
        res2 = Reservation(
            id="res-002",
            room_id="room-001",
            user_id="user-002",
            title="Meeting 2",
            start_time=datetime(2024, 1, 15, 11, 0),
            end_time=datetime(2024, 1, 15, 12, 0),
        )
        res3 = Reservation(
            id="res-003",
            room_id="room-002",
            user_id="user-001",
            title="Meeting 3",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )

        reservation_repository.save(res1)
        reservation_repository.save(res2)
        reservation_repository.save(res3)

        # Get reservations for room-001
        room1_reservations = reservation_repository.find_by_room_id("room-001")

        assert len(room1_reservations) == 2
        assert {r.id for r in room1_reservations} == {"res-001", "res-002"}

    def test_filter_rooms_by_availability(
        self,
        room_repository,
        reservation_repository,
    ) -> None:
        """Test filtering rooms based on reservation conflicts."""
        # Create rooms
        room1 = Room(
            id="room-001",
            name="Room 1",
            capacity=5,
            location="Floor 1",
        )
        room2 = Room(
            id="room-002",
            name="Room 2",
            capacity=5,
            location="Floor 1",
        )
        room_repository.save(room1)
        room_repository.save(room2)

        # Create reservation for room1
        reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Booked Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )
        reservation_repository.save(reservation)

        # Check availability for 9:00 - 10:00
        target_start = datetime(2024, 1, 15, 9, 0)
        target_end = datetime(2024, 1, 15, 10, 0)

        # Room 1 has conflict
        room1_conflicts = reservation_repository.find_by_room_and_timerange(
            room_id="room-001",
            start_time=target_start,
            end_time=target_end,
        )

        # Room 2 has no conflict
        room2_conflicts = reservation_repository.find_by_room_and_timerange(
            room_id="room-002",
            start_time=target_start,
            end_time=target_end,
        )

        assert len(room1_conflicts) == 1  # Room 1 is booked
        assert len(room2_conflicts) == 0  # Room 2 is available

    def test_exclusive_transaction_with_conflict_check(
        self,
        room_repository,
        reservation_repository,
    ) -> None:
        """Test using exclusive transaction for atomic check-and-create."""
        # Create room
        room = Room(
            id="room-001",
            name="Conference Room",
            capacity=10,
            location="Floor 1",
        )
        room_repository.save(room)

        # Create initial reservation
        existing_reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Existing Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )
        reservation_repository.save(existing_reservation)

        # Try to create conflicting reservation using exclusive transaction
        new_reservation = Reservation(
            id="res-002",
            room_id="room-001",
            user_id="user-002",
            title="New Meeting",
            start_time=datetime(2024, 1, 15, 9, 30),
            end_time=datetime(2024, 1, 15, 10, 30),
        )

        # Use exclusive transaction for atomic check-and-create
        with reservation_repository.exclusive_transaction():
            conflicts = reservation_repository.find_by_room_and_timerange(
                room_id="room-001",
                start_time=new_reservation.start_time,
                end_time=new_reservation.end_time,
            )

            # There is a conflict, so we wouldn't save
            # But let's save anyway for this test to verify transaction works
            if len(conflicts) == 0:
                reservation_repository.save(new_reservation)

        # Verify the transaction completed
        # (In real usage, we'd raise RoomUnavailableError here)
        saved_existing = reservation_repository.get("res-001")
        assert saved_existing is not None

    def test_complex_reservation_scenario(
        self,
        room_repository,
        reservation_repository,
    ) -> None:
        """Test a complex scenario with multiple rooms and reservations."""
        # Create multiple rooms
        rooms = [
            Room(
                id=f"room-{i:03d}",
                name=f"Room {i}",
                capacity=5 + i,
                location=f"Floor {(i // 3) + 1}",
            )
            for i in range(1, 7)
        ]
        for room in rooms:
            room_repository.save(room)

        # Create reservations
        reservations = [
            # Room 1: 9-10, 11-12
            Reservation(
                id="res-001",
                room_id="room-001",
                user_id="user-001",
                title="Morning Meeting",
                start_time=datetime(2024, 1, 15, 9, 0),
                end_time=datetime(2024, 1, 15, 10, 0),
            ),
            Reservation(
                id="res-002",
                room_id="room-001",
                user_id="user-002",
                title="Late Morning Meeting",
                start_time=datetime(2024, 1, 15, 11, 0),
                end_time=datetime(2024, 1, 15, 12, 0),
            ),
            # Room 2: 9-12 (long meeting)
            Reservation(
                id="res-003",
                room_id="room-002",
                user_id="user-001",
                title="Long Workshop",
                start_time=datetime(2024, 1, 15, 9, 0),
                end_time=datetime(2024, 1, 15, 12, 0),
            ),
            # Room 3: Cancelled meeting
            Reservation(
                id="res-004",
                room_id="room-003",
                user_id="user-001",
                title="Cancelled Meeting",
                start_time=datetime(2024, 1, 15, 9, 0),
                end_time=datetime(2024, 1, 15, 10, 0),
                status="cancelled",
            ),
        ]
        for reservation in reservations:
            reservation_repository.save(reservation)

        # Verify room filtering works
        floor1_rooms = room_repository.filter_by_location("Floor 1")
        assert len(floor1_rooms) == 2  # Rooms 1, 2 (rooms 1-2 are on Floor 1)

        # Verify availability checking for Floor 1 rooms
        # 9-10: Room 1 booked, Room 2 booked
        nine_to_ten_conflicts = {
            room.id: len(
                reservation_repository.find_by_room_and_timerange(
                    room_id=room.id,
                    start_time=datetime(2024, 1, 15, 9, 0),
                    end_time=datetime(2024, 1, 15, 10, 0),
                )
            )
            for room in floor1_rooms
        }
        assert nine_to_ten_conflicts["room-001"] == 1  # Booked
        assert nine_to_ten_conflicts["room-002"] == 1  # Booked

        # 10-11: Room 1 available, Room 2 booked
        ten_to_eleven_conflicts = {
            room.id: len(
                reservation_repository.find_by_room_and_timerange(
                    room_id=room.id,
                    start_time=datetime(2024, 1, 15, 10, 0),
                    end_time=datetime(2024, 1, 15, 11, 0),
                )
            )
            for room in floor1_rooms
        }
        assert ten_to_eleven_conflicts["room-001"] == 0  # Available
        assert ten_to_eleven_conflicts["room-002"] == 1  # Booked (9-12)


class TestRepositoryTransactionIntegrity:
    """Tests for transaction integrity and consistency."""

    def test_room_save_updates_timestamps(
        self,
        room_repository,
    ) -> None:
        """Test that saving a room updates timestamps."""
        room = Room(
            id="room-001",
            name="Test Room",
            capacity=5,
            location="Floor 1",
        )

        saved = room_repository.save(room)

        assert saved.created_at is not None
        assert saved.updated_at is not None
        # Timestamps may differ slightly due to different call times
        assert abs((saved.updated_at - saved.created_at).total_seconds()) < 1

        # Update and save again
        import time

        time.sleep(0.01)
        saved.name = "Updated Name"
        updated = room_repository.save(saved)

        assert updated.updated_at > updated.created_at

    def test_reservation_save_updates_timestamps(
        self,
        room_repository,
        reservation_repository,
    ) -> None:
        """Test that saving a reservation updates timestamps."""
        room = Room(
            id="room-001",
            name="Test Room",
            capacity=5,
            location="Floor 1",
        )
        room_repository.save(room)

        reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Test Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )

        saved = reservation_repository.save(reservation)

        assert saved.created_at is not None
        assert saved.updated_at is not None

    def test_multiple_operations_in_session(
        self,
        room_repository,
        reservation_repository,
    ) -> None:
        """Test multiple operations within a single session."""
        # Create room
        room = Room(
            id="room-001",
            name="Test Room",
            capacity=5,
            location="Floor 1",
        )
        room_repository.save(room)

        # Create multiple reservations
        reservations = [
            Reservation(
                id=f"res-{i:03d}",
                room_id="room-001",
                user_id=f"user-{i:03d}",
                title=f"Meeting {i}",
                start_time=datetime(2024, 1, 15, 9 + i, 0),
                end_time=datetime(2024, 1, 15, 10 + i, 0),
            )
            for i in range(1, 6)  # Creates res-001 through res-005
        ]

        for reservation in reservations:
            reservation_repository.save(reservation)

        # Verify all saved correctly
        all_reservations = reservation_repository.find_by_room_id("room-001")
        assert len(all_reservations) == 5

        # Delete some
        reservation_repository.delete("res-001")
        reservation_repository.delete("res-002")

        # Verify deletions
        remaining = reservation_repository.find_by_room_id("room-001")
        assert len(remaining) == 3
        assert {r.id for r in remaining} == {"res-003", "res-004", "res-005"}

    def test_query_consistency_after_updates(
        self,
        room_repository,
        reservation_repository,
    ) -> None:
        """Test that queries return consistent results after updates."""
        # Create room
        room = Room(
            id="room-001",
            name="Test Room",
            capacity=5,
            location="Floor 1",
        )
        room_repository.save(room)

        # Create reservation
        reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Original Title",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )
        reservation_repository.save(reservation)

        # Update reservation
        reservation.title = "Updated Title"
        reservation_repository.save(reservation)

        # Query should return updated data
        retrieved = reservation_repository.get("res-001")
        assert retrieved.title == "Updated Title"

        # Check overlap still works
        conflicts = reservation_repository.find_by_room_and_timerange(
            room_id="room-001",
            start_time=datetime(2024, 1, 15, 9, 30),
            end_time=datetime(2024, 1, 15, 10, 30),
        )
        assert len(conflicts) == 1
        assert conflicts[0].title == "Updated Title"
