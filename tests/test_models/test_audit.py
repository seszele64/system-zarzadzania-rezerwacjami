"""Tests for AuditFields mixin."""

import pytest
from sqlmodel import Field, SQLModel

from models.audit import AuditFields
from models.reservation import Reservation
from models.room import Room


class TestAuditFieldsMixin:
    """Test suite for AuditFields mixin."""

    def test_created_by_defaults_to_none(self):
        """Test that created_by defaults to None."""

        # Create a test class that uses AuditFields
        class TestModel(SQLModel, AuditFields):
            id: str = Field(default="test")

        model = TestModel()
        assert model.created_by is None

    def test_updated_by_defaults_to_none(self):
        """Test that updated_by defaults to None."""

        class TestModel(SQLModel, AuditFields):
            id: str = Field(default="test")

        model = TestModel()
        assert model.updated_by is None

    def test_created_by_rejects_empty_string(self):
        """Test that created_by rejects empty string."""

        class TestModel(SQLModel, AuditFields):
            id: str = Field(default="test")

        with pytest.raises(ValueError, match="User ID cannot be empty"):
            TestModel(created_by="")

    def test_updated_by_rejects_whitespace_only(self):
        """Test that updated_by rejects whitespace-only string."""

        class TestModel(SQLModel, AuditFields):
            id: str = Field(default="test")

        with pytest.raises(ValueError, match="User ID cannot be empty"):
            TestModel(updated_by="   ")

    def test_set_created_by_method(self):
        """Test set_created_by convenience method."""

        class TestModel(SQLModel, AuditFields):
            id: str = Field(default="test")

        model = TestModel()
        model.set_created_by("user-123")
        assert model.created_by == "user-123"

    def test_set_updated_by_method(self):
        """Test set_updated_by convenience method."""

        class TestModel(SQLModel, AuditFields):
            id: str = Field(default="test")

        model = TestModel()
        model.set_updated_by("user-456")
        assert model.updated_by == "user-456"


class TestRoomAuditFields:
    """Test that Room inherits audit fields correctly."""

    def test_room_inherits_created_by(self):
        """Test Room inherits created_by field."""
        room = Room(
            id="room-001",
            name="Test Room",
            capacity=10,
            location="Floor 1",
        )
        assert room.created_by is None

    def test_room_inherits_updated_by(self):
        """Test Room inherits updated_by field."""
        room = Room(
            id="room-001",
            name="Test Room",
            capacity=10,
            location="Floor 1",
        )
        assert room.updated_by is None

    def test_room_created_by_can_be_set(self):
        """Test Room created_by can be set."""
        room = Room(
            id="room-001",
            name="Test Room",
            capacity=10,
            location="Floor 1",
            created_by="user-123",
        )
        assert room.created_by == "user-123"

    def test_room_updated_by_can_be_set(self):
        """Test Room updated_by can be set."""
        room = Room(
            id="room-001",
            name="Test Room",
            capacity=10,
            location="Floor 1",
            updated_by="user-456",
        )
        assert room.updated_by == "user-456"


class TestReservationAuditFields:
    """Test that Reservation inherits audit fields correctly."""

    def test_reservation_inherits_created_by(self):
        """Test Reservation inherits created_by field."""
        from datetime import datetime, timedelta

        reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Test Meeting",
            start_time=datetime.now() + timedelta(hours=1),
            end_time=datetime.now() + timedelta(hours=2),
        )
        assert reservation.created_by is None

    def test_reservation_inherits_updated_by(self):
        """Test Reservation inherits updated_by field."""
        from datetime import datetime, timedelta

        reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Test Meeting",
            start_time=datetime.now() + timedelta(hours=1),
            end_time=datetime.now() + timedelta(hours=2),
        )
        assert reservation.updated_by is None

    def test_reservation_created_by_can_be_set(self):
        """Test Reservation created_by can be set."""
        from datetime import datetime, timedelta

        reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Test Meeting",
            start_time=datetime.now() + timedelta(hours=1),
            end_time=datetime.now() + timedelta(hours=2),
            created_by="user-123",
        )
        assert reservation.created_by == "user-123"

    def test_reservation_updated_by_can_be_set(self):
        """Test Reservation updated_by can be set."""
        from datetime import datetime, timedelta

        reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Test Meeting",
            start_time=datetime.now() + timedelta(hours=1),
            end_time=datetime.now() + timedelta(hours=2),
            updated_by="user-456",
        )
        assert reservation.updated_by == "user-456"
