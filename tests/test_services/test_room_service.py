"""Unit tests for RoomService.

This module tests the RoomService class with mocked repositories to verify
business logic without database dependencies.
"""

from __future__ import annotations

from unittest.mock import MagicMock, create_autospec

import pytest

from models import Room, RoomStatus
from models.exceptions import (
    DuplicateRoomNameError,
    ForbiddenError,
    RoomHasActiveReservationsError,
    RoomNotFoundError,
)
from models.role import Role
from models.user import User
from repositories import ReservationRepository, RoomRepository, UserRepository
from services import RoomService
from services.authorization_service import AuthorizationService


class TestRoomService:
    """Test suite for RoomService."""

    @pytest.fixture
    def mock_room_repo(self) -> MagicMock:
        """Create a mock RoomRepository."""
        repo = create_autospec(RoomRepository, instance=True)
        # Default to no duplicates (unique name check returns False)
        repo.exists_by_name.return_value = False
        return repo

    @pytest.fixture
    def mock_reservation_repo(self) -> MagicMock:
        """Create a mock ReservationRepository."""
        repo = create_autospec(ReservationRepository, instance=True)
        # Default to no active reservations
        repo.has_active_reservations.return_value = False
        return repo

    @pytest.fixture
    def mock_user_repo(self) -> MagicMock:
        """Create a mock UserRepository."""
        return create_autospec(UserRepository, instance=True)

    @pytest.fixture
    def mock_auth_service(self, mock_user_repo: MagicMock) -> AuthorizationService:
        """Create an AuthorizationService with mock user repo."""
        return AuthorizationService(mock_user_repo)

    @pytest.fixture
    def admin_user(self) -> User:
        """Create an admin user for testing."""
        return User(
            id="admin-001",
            name="Admin User",
            email="admin@example.com",
            role=Role.ADMIN,
            is_active=True,
        )

    @pytest.fixture
    def regular_user(self) -> User:
        """Create a regular user for testing."""
        return User(
            id="user-001",
            name="Regular User",
            email="user@example.com",
            role=Role.USER,
            is_active=True,
        )

    @pytest.fixture
    def room_service(
        self,
        mock_room_repo: MagicMock,
        mock_reservation_repo: MagicMock,
        mock_auth_service: AuthorizationService,
    ) -> RoomService:
        """Create a RoomService with mocked repositories and auth service."""
        return RoomService(mock_room_repo, mock_reservation_repo, mock_auth_service)

    def test_create_room_success(
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test successful room creation."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
        expected_room = Room(
            id="test-id",
            name="Conference Room",
            capacity=10,
            location="Floor 1",
            amenities=["projector"],
        )
        mock_room_repo.save.return_value = expected_room

        # Act
        room_service.create_room(
            "admin-001",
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
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test room creation without amenities."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
        expected_room = Room(
            id="test-id",
            name="Simple Room",
            capacity=5,
            location="Floor 2",
        )
        mock_room_repo.save.return_value = expected_room

        # Act
        room_service.create_room(
            "admin-001",
            name="Simple Room",
            capacity=5,
            location="Floor 2",
        )

        # Assert
        mock_room_repo.save.assert_called_once()
        saved_room = mock_room_repo.save.call_args[0][0]
        assert saved_room.amenities == []

    def test_create_room_with_audit_user(
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test room creation with created_by audit field."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
        expected_room = Room(
            id="test-id",
            name="Audited Room",
            capacity=10,
            location="Floor 1",
        )
        mock_room_repo.save.return_value = expected_room

        # Act
        room_service.create_room(
            "admin-001",
            name="Audited Room",
            capacity=10,
            location="Floor 1",
            created_by="user-123",
        )

        # Assert
        mock_room_repo.save.assert_called_once()
        saved_room = mock_room_repo.save.call_args[0][0]
        assert saved_room.created_by == "user-123"

    def test_create_room_without_audit_user(
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test room creation without created_by audit field."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
        expected_room = Room(
            id="test-id",
            name="Simple Room",
            capacity=5,
            location="Floor 2",
        )
        mock_room_repo.save.return_value = expected_room

        # Act
        room_service.create_room(
            "admin-001",
            name="Simple Room",
            capacity=5,
            location="Floor 2",
        )

        # Assert
        mock_room_repo.save.assert_called_once()
        saved_room = mock_room_repo.save.call_args[0][0]
        assert saved_room.created_by is None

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
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test successful room update."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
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
        room_service.update_room(
            "admin-001",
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
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test updating a non-existent room."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
        mock_room_repo.get.return_value = None

        # Act & Assert
        with pytest.raises(RoomNotFoundError) as exc_info:
            room_service.update_room("admin-001", "non-existent", name="New Name")

        assert "non-existent" in str(exc_info.value)
        mock_room_repo.get.assert_called_once_with("non-existent")

    def test_update_room_partial(
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test partial room update."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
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
        room_service.update_room("admin-001", "room-001", name="Updated Name")

        # Assert
        assert existing_room.name == "Updated Name"
        assert existing_room.capacity == 5  # Unchanged
        assert existing_room.location == "Floor 1"  # Unchanged

    def test_delete_room_success(
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test successful room deletion when no active reservations exist."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
        mock_reservation_repo.has_active_reservations.return_value = False
        mock_room_repo.delete.return_value = True

        # Act
        result = room_service.delete_room("admin-001", "room-001")

        # Assert
        mock_reservation_repo.has_active_reservations.assert_called_once_with(
            "room-001"
        )
        mock_room_repo.delete.assert_called_once_with("room-001")
        assert result is True

    def test_delete_room_not_found(
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test deleting a non-existent room."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
        mock_reservation_repo.has_active_reservations.return_value = False
        mock_room_repo.delete.return_value = False

        # Act
        result = room_service.delete_room("admin-001", "non-existent")

        # Assert
        mock_reservation_repo.has_active_reservations.assert_called_once_with(
            "non-existent"
        )
        mock_room_repo.delete.assert_called_once_with("non-existent")
        assert result is False

    def test_delete_room_with_active_reservations_raises_error(
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that deleting a room with active reservations raises an error."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
        mock_reservation_repo.has_active_reservations.return_value = True

        # Act & Assert
        with pytest.raises(RoomHasActiveReservationsError) as exc_info:
            room_service.delete_room("admin-001", "room-001")

        assert "room-001" in str(exc_info.value)
        assert "active reservations" in str(exc_info.value)
        mock_reservation_repo.has_active_reservations.assert_called_once_with(
            "room-001"
        )
        mock_room_repo.delete.assert_not_called()

    def test_delete_room_checks_active_reservations_before_deletion(
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that has_active_reservations is checked before delete_repo.delete."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
        mock_reservation_repo.has_active_reservations.return_value = True

        # Act
        from contextlib import suppress

        with suppress(RoomHasActiveReservationsError):
            room_service.delete_room("admin-001", "room-001")

        # Assert - verify order: has_active_reservations called first, delete not called
        assert mock_reservation_repo.has_active_reservations.call_count == 1, (
            "has_active_reservations should be called"
        )
        assert mock_room_repo.delete.call_count == 0, (
            "delete should not be called when active reservations exist"
        )

    def test_delete_room_with_only_past_reservations_succeeds(
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that deleting a room with only past reservations succeeds."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
        # has_active_reservations returns False for rooms with only past reservations
        mock_reservation_repo.has_active_reservations.return_value = False
        mock_room_repo.delete.return_value = True

        # Act
        result = room_service.delete_room("admin-001", "room-001")

        # Assert
        mock_reservation_repo.has_active_reservations.assert_called_once_with(
            "room-001"
        )
        mock_room_repo.delete.assert_called_once_with("room-001")
        assert result is True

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
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that update_room ignores invalid fields."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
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
        room_service.update_room(
            "admin-001",
            "room-001",
            name="Valid Update",
            invalid_field="Should be ignored",
            another_invalid=123,
        )

        # Assert
        assert existing_room.name == "Valid Update"
        assert not hasattr(existing_room, "invalid_field")

    def test_update_room_with_audit_user(
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test room update with updated_by audit field."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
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
            capacity=5,
            location="Floor 1",
            version=2,
        )
        mock_room_repo.get.return_value = existing_room
        mock_room_repo.save.return_value = updated_room

        # Act
        room_service.update_room(
            "admin-001",
            "room-001",
            updated_by="user-456",
            name="New Name",
        )

        # Assert
        mock_room_repo.save.assert_called_once()
        saved_room = mock_room_repo.save.call_args[0][0]
        assert saved_room.updated_by == "user-456"

    def test_update_room_without_audit_user(
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test room update without updated_by audit field."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
        existing_room = Room(
            id="room-001",
            name="Old Name",
            capacity=5,
            location="Floor 1",
            version=1,
        )
        mock_room_repo.get.return_value = existing_room
        mock_room_repo.save.return_value = existing_room

        # Act
        room_service.update_room(
            "admin-001",
            "room-001",
            name="New Name",
        )

        # Assert
        mock_room_repo.save.assert_called_once()
        saved_room = mock_room_repo.save.call_args[0][0]
        assert saved_room.updated_by is None

    def test_create_room_duplicate_name_raises_error(
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that creating a room with duplicate name raises error."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
        mock_room_repo.exists_by_name.return_value = True

        # Act & Assert
        with pytest.raises(DuplicateRoomNameError) as exc_info:
            room_service.create_room(
                "admin-001",
                name="Conference Room",
                capacity=10,
                location="Floor 1",
            )

        assert "Conference Room" in str(exc_info.value)
        mock_room_repo.exists_by_name.assert_called_once_with("Conference Room")
        mock_room_repo.save.assert_not_called()

    def test_create_room_duplicate_name_case_insensitive_raises_error(
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that creating a room with duplicate name (different case)
        raises error."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
        mock_room_repo.exists_by_name.return_value = True

        # Act & Assert
        with pytest.raises(DuplicateRoomNameError) as exc_info:
            room_service.create_room(
                "admin-001",
                name="CONFERENCE ROOM",
                capacity=10,
                location="Floor 1",
            )

        assert "CONFERENCE ROOM" in str(exc_info.value)
        mock_room_repo.exists_by_name.assert_called_once_with("CONFERENCE ROOM")
        mock_room_repo.save.assert_not_called()

    def test_create_room_unique_name_succeeds(
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that creating a room with unique name succeeds."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
        expected_room = Room(
            id="test-id",
            name="Unique Room Name",
            capacity=10,
            location="Floor 1",
        )
        mock_room_repo.exists_by_name.return_value = False
        mock_room_repo.save.return_value = expected_room

        # Act
        room_service.create_room(
            "admin-001",
            name="Unique Room Name",
            capacity=10,
            location="Floor 1",
        )

        # Assert
        mock_room_repo.exists_by_name.assert_called_once_with("Unique Room Name")
        mock_room_repo.save.assert_called_once()

    def test_update_room_duplicate_name_raises_error(
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that updating a room name to a duplicate raises error."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
        existing_room = Room(
            id="room-001",
            name="Original Name",
            capacity=5,
            location="Floor 1",
            version=1,
        )
        mock_room_repo.get.return_value = existing_room
        mock_room_repo.exists_by_name.return_value = True

        # Act & Assert
        with pytest.raises(DuplicateRoomNameError) as exc_info:
            room_service.update_room(
                "admin-001",
                "room-001",
                name="Duplicate Name",
            )

        assert "Duplicate Name" in str(exc_info.value)
        mock_room_repo.exists_by_name.assert_called_once_with(
            "Duplicate Name", exclude_id="room-001"
        )
        mock_room_repo.save.assert_not_called()

    def test_update_room_duplicate_name_case_insensitive_raises_error(
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that updating a room name to duplicate (different case) raises error."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
        existing_room = Room(
            id="room-001",
            name="Original Name",
            capacity=5,
            location="Floor 1",
            version=1,
        )
        mock_room_repo.get.return_value = existing_room
        mock_room_repo.exists_by_name.return_value = True

        # Act & Assert
        with pytest.raises(DuplicateRoomNameError) as exc_info:
            room_service.update_room(
                "admin-001",
                "room-001",
                name="ORIGINAL NAME",
            )

        assert "ORIGINAL NAME" in str(exc_info.value)
        mock_room_repo.exists_by_name.assert_called_once_with(
            "ORIGINAL NAME", exclude_id="room-001"
        )
        mock_room_repo.save.assert_not_called()

    def test_update_room_unique_name_succeeds(
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that updating a room name to a unique name succeeds."""
        # Arrange
        mock_user_repo.get.return_value = admin_user
        existing_room = Room(
            id="room-001",
            name="Original Name",
            capacity=5,
            location="Floor 1",
            version=1,
        )
        updated_room = Room(
            id="room-001",
            name="Unique New Name",
            capacity=5,
            location="Floor 1",
            version=2,
        )
        mock_room_repo.get.return_value = existing_room
        mock_room_repo.exists_by_name.return_value = False
        mock_room_repo.save.return_value = updated_room

        # Act
        room_service.update_room(
            "admin-001",
            "room-001",
            name="Unique New Name",
        )

        # Assert
        mock_room_repo.exists_by_name.assert_called_once_with(
            "Unique New Name", exclude_id="room-001"
        )
        mock_room_repo.save.assert_called_once()

    # Authorization Tests

    def test_create_room_forbidden_for_non_admin(
        self,
        room_service: RoomService,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test that non-admin user gets ForbiddenError on create_room."""
        # Arrange
        mock_user_repo.get.return_value = regular_user

        # Act & Assert
        with pytest.raises(ForbiddenError) as exc_info:
            room_service.create_room(
                "user-001",
                name="Conference Room",
                capacity=10,
                location="Floor 1",
            )

        assert "user-001" in str(exc_info.value)
        assert "not authorized" in str(exc_info.value)

    def test_update_room_forbidden_for_non_admin(
        self,
        room_service: RoomService,
        mock_user_repo: MagicMock,
        regular_user: User,
        mock_room_repo: MagicMock,
    ) -> None:
        """Test that non-admin user gets ForbiddenError on update_room."""
        # Arrange
        mock_user_repo.get.return_value = regular_user
        existing_room = Room(
            id="room-001",
            name="Room Name",
            capacity=5,
            location="Floor 1",
            version=1,
        )
        mock_room_repo.get.return_value = existing_room

        # Act & Assert
        with pytest.raises(ForbiddenError) as exc_info:
            room_service.update_room(
                "user-001",
                "room-001",
                name="New Name",
            )

        assert "user-001" in str(exc_info.value)
        assert "not authorized" in str(exc_info.value)

    def test_delete_room_forbidden_for_non_admin(
        self,
        room_service: RoomService,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test that non-admin user gets ForbiddenError on delete_room."""
        # Arrange
        mock_user_repo.get.return_value = regular_user

        # Act & Assert
        with pytest.raises(ForbiddenError) as exc_info:
            room_service.delete_room("user-001", "room-001")

        assert "user-001" in str(exc_info.value)
        assert "not authorized" in str(exc_info.value)

    def test_get_room_works_without_authorization(
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
    ) -> None:
        """Test that read operations work without authorization."""
        # Arrange
        expected_room = Room(
            id="room-001",
            name="Conference Room",
            capacity=10,
            location="Floor 1",
        )
        mock_room_repo.get.return_value = expected_room

        # Act - no authorization required
        result = room_service.get_room("room-001")

        # Assert
        assert result == expected_room

    def test_get_all_rooms_works_without_authorization(
        self,
        room_service: RoomService,
        mock_room_repo: MagicMock,
    ) -> None:
        """Test that get_all_rooms works without authorization."""
        # Arrange
        rooms = [
            Room(id="room-001", name="Room 1", capacity=5, location="Floor 1"),
            Room(id="room-002", name="Room 2", capacity=10, location="Floor 2"),
        ]
        mock_room_repo.get_all.return_value = rooms

        # Act - no authorization required
        result = room_service.get_all_rooms(include_inactive=False)

        # Assert
        assert len(result) == 2
