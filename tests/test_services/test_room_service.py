"""Unit tests for RoomService.

This module tests the RoomService class with mocked repositories to verify
business logic without database dependencies.
"""

from __future__ import annotations

import pytest
from unittest.mock import MagicMock, create_autospec

from models import Room, RoomStatus
from models.exceptions import RoomNotFoundError
from repositories import RoomRepository
from services import RoomService


class TestRoomService:
    """Test suite for RoomService."""

    @pytest.fixture
    def mock_room_repo(self) -> MagicMock:
        """Create a mock RoomRepository."""
        return create_autospec(RoomRepository, instance=True)

    @pytest.fixture
    def room_service(self, mock_room_repo: MagicMock) -> RoomService:
        """Create a RoomService with mocked repository."""
        return RoomService(mock_room_repo)

    def test_create_room_success(
        self, room_service: RoomService, mock_room_repo: MagicMock
    ) -> None:
        """Test successful room creation."""
        # Arrange
        expected_room = Room(
            id="test-id",
            name="Conference Room",
            capacity=10,
            location="Floor 1",
            amenities=["projector"],
        )
        mock_room_repo.save.return_value = expected_room

        # Act
        result = room_service.create_room(
            name="Conference Room",
            capacity=10,
            location="Floor 1",
            amenities=["projector"],
        )

        # Assert
        mock_room_repo.save.assert_called_once()
        saved_room = mock_room_repo.save.call_args[0][0]
        assert saved_room.name == "Conference Room"
        assert saved_room.capacity == 10
        assert saved_room.location == "Floor 1"
        assert saved_room.amenities == ["projector"]
        assert saved_room.status == RoomStatus.ACTIVE
        assert saved_room.version == 1

    def test_create_room_without_amenities(
        self, room_service: RoomService, mock_room_repo: MagicMock
    ) -> None:
        """Test room creation without amenities."""
        # Arrange
        expected_room = Room(
            id="test-id",
            name="Simple Room",
            capacity=5,
            location="Floor 2",
        )
        mock_room_repo.save.return_value = expected_room

        # Act
        result = room_service.create_room(
            name="Simple Room",
            capacity=5,
            location="Floor 2",
        )

        # Assert
        mock_room_repo.save.assert_called_once()
        saved_room = mock_room_repo.save.call_args[0][0]
        assert saved_room.amenities == []

    def test_get_room_found(
        self, room_service: RoomService, mock_room_repo: MagicMock
    ) -> None:
        """Test getting an existing room."""
        # Arrange
        expected_room = Room(
            id="room-001",
            name="Conference Room",
            capacity=10,
            location="Floor 1",
        )
        mock_room_repo.get.return_value = expected_room

        # Act
        result = room_service.get_room("room-001")

        # Assert
        mock_room_repo.get.assert_called_once_with("room-001")
        assert result == expected_room

    def test_get_room_not_found(
        self, room_service: RoomService, mock_room_repo: MagicMock
    ) -> None:
        """Test getting a non-existent room."""
        # Arrange
        mock_room_repo.get.return_value = None

        # Act
        result = room_service.get_room("non-existent")

        # Assert
        mock_room_repo.get.assert_called_once_with("non-existent")
        assert result is None

    def test_get_all_rooms_active_only(
        self, room_service: RoomService, mock_room_repo: MagicMock
    ) -> None:
        """Test getting only active rooms."""
        # Arrange
        rooms = [
            Room(id="room-001", name="Room 1", capacity=5, location="Floor 1"),
            Room(id="room-002", name="Room 2", capacity=10, location="Floor 2"),
        ]
        mock_room_repo.get_all.return_value = rooms

        # Act
        result = room_service.get_all_rooms(include_inactive=False)

        # Assert
        mock_room_repo.get_all.assert_called_once_with(include_inactive=False)
        assert len(result) == 2

    def test_get_all_rooms_include_inactive(
        self, room_service: RoomService, mock_room_repo: MagicMock
    ) -> None:
        """Test getting all rooms including inactive."""
        # Arrange
        rooms = [
            Room(id="room-001", name="Room 1", capacity=5, location="Floor 1"),
            Room(
                id="room-002",
                name="Room 2",
                capacity=10,
                location="Floor 2",
                status=RoomStatus.INACTIVE,
            ),
        ]
        mock_room_repo.get_all.return_value = rooms

        # Act
        result = room_service.get_all_rooms(include_inactive=True)

        # Assert
        mock_room_repo.get_all.assert_called_once_with(include_inactive=True)
        assert len(result) == 2

    def test_update_room_success(
        self, room_service: RoomService, mock_room_repo: MagicMock
    ) -> None:
        """Test successful room update."""
        # Arrange
        existing_room = Room(
            id="room-001",
            name="Old Name",
            capacity=5,
            location="Floor 1",
            version=1,
        )
        updated_room = Room(
            id="room-001",
            name="New Name",
            capacity=10,
            location="Floor 2",
            version=2,
        )
        mock_room_repo.get.return_value = existing_room
        mock_room_repo.save.return_value = updated_room

        # Act
        result = room_service.update_room(
            "room-001",
            name="New Name",
            capacity=10,
            location="Floor 2",
        )

        # Assert
        mock_room_repo.get.assert_called_once_with("room-001")
        mock_room_repo.save.assert_called_once()
        assert existing_room.name == "New Name"
        assert existing_room.capacity == 10
        assert existing_room.location == "Floor 2"

    def test_update_room_not_found(
        self, room_service: RoomService, mock_room_repo: MagicMock
    ) -> None:
        """Test updating a non-existent room."""
        # Arrange
        mock_room_repo.get.return_value = None

        # Act & Assert
        with pytest.raises(RoomNotFoundError) as exc_info:
            room_service.update_room("non-existent", name="New Name")

        assert "non-existent" in str(exc_info.value)
        mock_room_repo.get.assert_called_once_with("non-existent")

    def test_update_room_partial(
        self, room_service: RoomService, mock_room_repo: MagicMock
    ) -> None:
        """Test partial room update."""
        # Arrange
        existing_room = Room(
            id="room-001",
            name="Room Name",
            capacity=5,
            location="Floor 1",
            version=1,
        )
        mock_room_repo.get.return_value = existing_room
        mock_room_repo.save.return_value = existing_room

        # Act
        result = room_service.update_room("room-001", name="Updated Name")

        # Assert
        assert existing_room.name == "Updated Name"
        assert existing_room.capacity == 5  # Unchanged
        assert existing_room.location == "Floor 1"  # Unchanged

    def test_delete_room_success(
        self, room_service: RoomService, mock_room_repo: MagicMock
    ) -> None:
        """Test successful room deletion."""
        # Arrange
        mock_room_repo.delete.return_value = True

        # Act
        result = room_service.delete_room("room-001")

        # Assert
        mock_room_repo.delete.assert_called_once_with("room-001")
        assert result is True

    def test_delete_room_not_found(
        self, room_service: RoomService, mock_room_repo: MagicMock
    ) -> None:
        """Test deleting a non-existent room."""
        # Arrange
        mock_room_repo.delete.return_value = False

        # Act
        result = room_service.delete_room("non-existent")

        # Assert
        mock_room_repo.delete.assert_called_once_with("non-existent")
        assert result is False

    def test_get_rooms_by_location(
        self, room_service: RoomService, mock_room_repo: MagicMock
    ) -> None:
        """Test filtering rooms by location."""
        # Arrange
        rooms = [
            Room(
                id="room-001", name="Room 1", capacity=5, location="Floor 1, Building A"
            ),
            Room(
                id="room-002",
                name="Room 2",
                capacity=10,
                location="Floor 1, Building B",
            ),
        ]
        mock_room_repo.filter_by_location.return_value = rooms

        # Act
        result = room_service.get_rooms_by_location("Floor 1")

        # Assert
        mock_room_repo.filter_by_location.assert_called_once_with("Floor 1")
        assert len(result) == 2

    def test_get_room_by_name_found(
        self, room_service: RoomService, mock_room_repo: MagicMock
    ) -> None:
        """Test finding a room by name."""
        # Arrange
        expected_room = Room(
            id="room-001",
            name="Conference Room",
            capacity=10,
            location="Floor 1",
        )
        mock_room_repo.get_by_name.return_value = expected_room

        # Act
        result = room_service.get_room_by_name("Conference Room")

        # Assert
        mock_room_repo.get_by_name.assert_called_once_with("Conference Room")
        assert result == expected_room

    def test_get_room_by_name_not_found(
        self, room_service: RoomService, mock_room_repo: MagicMock
    ) -> None:
        """Test finding a non-existent room by name."""
        # Arrange
        mock_room_repo.get_by_name.return_value = None

        # Act
        result = room_service.get_room_by_name("Non-existent Room")

        # Assert
        mock_room_repo.get_by_name.assert_called_once_with("Non-existent Room")
        assert result is None

    def test_update_room_ignores_invalid_fields(
        self, room_service: RoomService, mock_room_repo: MagicMock
    ) -> None:
        """Test that update_room ignores invalid fields."""
        # Arrange
        existing_room = Room(
            id="room-001",
            name="Room Name",
            capacity=5,
            location="Floor 1",
            version=1,
        )
        mock_room_repo.get.return_value = existing_room
        mock_room_repo.save.return_value = existing_room

        # Act
        result = room_service.update_room(
            "room-001",
            name="Valid Update",
            invalid_field="Should be ignored",
            another_invalid=123,
        )

        # Assert
        assert existing_room.name == "Valid Update"
        assert not hasattr(existing_room, "invalid_field")
