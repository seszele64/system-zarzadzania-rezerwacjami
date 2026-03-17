"""Tests for the Room model."""

from datetime import datetime

import pytest
from pydantic import ValidationError

from models.room import Room, RoomStatus


class TestRoom:
    """Test suite for Room model."""

    def test_room_creation(self, sample_room: Room) -> None:
        """Test successful room creation with valid data."""
        assert sample_room.id == "room-001"
        assert sample_room.name == "Conference Room A"
        assert sample_room.capacity == 10
        assert sample_room.location == "Floor 1"
        assert sample_room.amenities == ["projector", "whiteboard"]
        assert sample_room.status == RoomStatus.ACTIVE

    def test_room_validation_fails_for_invalid_capacity(self) -> None:
        """Test that room creation fails when capacity is not greater than 0."""
        with pytest.raises(ValidationError) as exc_info:
            Room(
                id="room-002",
                name="Test Room",
                capacity=0,
                location="Floor 1",
            )
        assert "capacity" in str(exc_info.value).lower()

    def test_room_validation_fails_for_empty_name(self) -> None:
        """Test that room creation fails with empty name."""
        with pytest.raises(ValidationError) as exc_info:
            Room(
                id="room-002",
                name="",
                capacity=5,
                location="Floor 1",
            )
        assert "name" in str(exc_info.value).lower()

    def test_room_validation_fails_for_name_too_long(self) -> None:
        """Test that room creation fails when name exceeds 100 characters."""
        with pytest.raises(ValidationError) as exc_info:
            Room(
                id="room-002",
                name="A" * 101,
                capacity=5,
                location="Floor 1",
            )
        assert "name" in str(exc_info.value).lower()

    def test_room_name_trimming(self, sample_room: Room) -> None:
        """Test that room name whitespace is trimmed."""
        room = Room(
            id="room-003",
            name="  Trimmed Name  ",
            capacity=5,
            location="Floor 2",
        )
        assert room.name == "Trimmed Name"

    def test_room_status_default(self) -> None:
        """Test that default room status is ACTIVE."""
        room = Room(
            id="room-004",
            name="Default Status Room",
            capacity=5,
            location="Floor 3",
        )
        assert room.status == RoomStatus.ACTIVE

    def test_room_status_enum_values(self) -> None:
        """Test that RoomStatus enum has all expected values."""
        assert RoomStatus.ACTIVE == "active"
        assert RoomStatus.INACTIVE == "inactive"
        assert RoomStatus.MAINTENANCE == "maintenance"

    def test_room_is_available(self) -> None:
        """Test that is_available() returns correct value based on status."""
        active_room = Room(
            id="room-005",
            name="Active Room",
            capacity=5,
            location="Floor 1",
            status=RoomStatus.ACTIVE,
        )
        assert active_room.is_available() is True

        inactive_room = Room(
            id="room-006",
            name="Inactive Room",
            capacity=5,
            location="Floor 1",
            status=RoomStatus.INACTIVE,
        )
        assert inactive_room.is_available() is False

        maintenance_room = Room(
            id="room-007",
            name="Maintenance Room",
            capacity=5,
            location="Floor 1",
            status=RoomStatus.MAINTENANCE,
        )
        assert maintenance_room.is_available() is False

    def test_room_amenities_default(self) -> None:
        """Test that default amenities is an empty list."""
        room = Room(
            id="room-008",
            name="No Amenities Room",
            capacity=5,
            location="Floor 1",
        )
        assert room.amenities == []

    def test_room_with_amenities(self) -> None:
        """Test that amenities can be set properly."""
        room = Room(
            id="room-009",
            name="Fully Equipped Room",
            capacity=20,
            location="Floor 2",
            amenities=["projector", "whiteboard", "video_conference", "coffee_machine"],
        )
        assert len(room.amenities) == 4
        assert "projector" in room.amenities
        assert "whiteboard" in room.amenities
        assert "video_conference" in room.amenities
        assert "coffee_machine" in room.amenities
