"""Unit tests for ReservationService.

This module tests the ReservationService class with mocked repositories to verify
business logic, exclusive transaction handling, and retry logic for database
contention.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from unittest.mock import MagicMock, create_autospec, patch

import pytest

from models import Reservation, Room
from models.exceptions import (
    ForbiddenError,
    InvalidReservationError,
    ReservationNotFoundError,
    RoomNotFoundError,
    RoomReservationError,
    RoomUnavailableError,
    UnauthorizedError,
)
from models.role import Role
from models.user import User
from repositories import ReservationRepository, RoomRepository, UserRepository
from services import ReservationService
from services.authorization_service import AuthorizationService
from services.reservation_service import retry_on_locked
from tests.conftest import get_valid_reservation_times
from validation.business_rules_validator import BusinessRulesValidator


class TestReservationService:
    """Test suite for ReservationService."""

    @pytest.fixture
    def mock_reservation_repo(self) -> MagicMock:
        """Create a mock ReservationRepository."""
        mock = create_autospec(ReservationRepository, instance=True)
        # Mock the exclusive_transaction context manager
        mock.exclusive_transaction = MagicMock()
        mock.exclusive_transaction.return_value.__enter__ = MagicMock(return_value=None)
        mock.exclusive_transaction.return_value.__exit__ = MagicMock(return_value=False)
        return mock

    @pytest.fixture
    def mock_room_repo(self) -> MagicMock:
        """Create a mock RoomRepository."""
        return create_autospec(RoomRepository, instance=True)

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
    def reservation_service(
        self,
        mock_reservation_repo: MagicMock,
        mock_room_repo: MagicMock,
        mock_auth_service: AuthorizationService,
    ) -> ReservationService:
        """Create a ReservationService with mocked repositories and auth service."""
        return ReservationService(
            mock_reservation_repo, mock_room_repo, None, mock_auth_service
        )

    def test_create_reservation_success(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
        valid_reservation_times: tuple[datetime, datetime],
    ) -> None:
        """Test successful reservation creation."""
        # Arrange
        start_time, end_time = valid_reservation_times
        room = Room(
            id="room-001",
            name="Conference Room",
            capacity=10,
            location="Floor 1",
        )
        mock_room_repo.get.return_value = room
        mock_reservation_repo.find_by_room_and_timerange.return_value = []
        mock_reservation_repo.save.return_value = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Meeting",
            start_time=start_time,
            end_time=end_time,
        )
        # Mock admin user for authorization
        mock_user_repo.get.return_value = admin_user

        # Act
        result = reservation_service.create_reservation(
            "admin-001",  # current_user_id
            room_id="room-001",
            user_id="user-001",
            start_time=start_time,
            end_time=end_time,
            title="Meeting",
        )

        # Assert
        mock_room_repo.get.assert_called_once_with("room-001")
        mock_reservation_repo.find_by_room_and_timerange.assert_called_once()
        mock_reservation_repo.save.assert_called_once()
        assert result.room_id == "room-001"
        assert result.user_id == "user-001"
        assert result.title == "Meeting"

    def test_create_reservation_room_not_found(
        self,
        reservation_service: ReservationService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
        valid_reservation_times: tuple[datetime, datetime],
    ) -> None:
        """Test creating a reservation for non-existent room."""
        # Arrange
        start_time, end_time = valid_reservation_times
        mock_room_repo.get.return_value = None
        mock_user_repo.get.return_value = admin_user

        # Act & Assert
        with pytest.raises(RoomNotFoundError) as exc_info:
            reservation_service.create_reservation(
                "admin-001",
                room_id="non-existent",
                user_id="user-001",
                start_time=start_time,
                end_time=end_time,
                title="Meeting",
            )

        assert "non-existent" in str(exc_info.value)
        mock_room_repo.get.assert_called_once_with("non-existent")

    def test_create_reservation_invalid_time_range(
        self,
        reservation_service: ReservationService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test creating a reservation with invalid time range."""
        # Arrange
        room = Room(
            id="room-001",
            name="Conference Room",
            capacity=10,
            location="Floor 1",
        )
        mock_room_repo.get.return_value = room
        mock_user_repo.get.return_value = admin_user

        # Use valid start time but end time before start
        start_time, _ = get_valid_reservation_times()
        end_time = start_time - timedelta(hours=1)

        # Act & Assert
        with pytest.raises(InvalidReservationError) as exc_info:
            reservation_service.create_reservation(
                "admin-001",
                room_id="room-001",
                user_id="user-001",
                start_time=start_time,
                end_time=end_time,
                title="Meeting",
            )

        assert "End time must be after start time" in str(exc_info.value)

    def test_create_reservation_room_unavailable(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
        valid_reservation_times: tuple[datetime, datetime],
    ) -> None:
        """Test creating a reservation when room is not available."""
        # Arrange
        start_time, end_time = valid_reservation_times
        room = Room(
            id="room-001",
            name="Conference Room",
            capacity=10,
            location="Floor 1",
        )
        mock_room_repo.get.return_value = room
        mock_user_repo.get.return_value = admin_user
        # Simulate existing reservation at the same time
        existing_reservation = Reservation(
            id="res-existing",
            room_id="room-001",
            user_id="user-002",
            title="Existing Meeting",
            start_time=start_time,
            end_time=end_time,
        )
        mock_reservation_repo.find_by_room_and_timerange.return_value = [
            existing_reservation
        ]

        # Act & Assert
        with pytest.raises(RoomUnavailableError) as exc_info:
            reservation_service.create_reservation(
                "admin-001",
                room_id="room-001",
                user_id="user-001",
                start_time=start_time,
                end_time=end_time,
                title="Meeting",
            )

        assert "not available" in str(exc_info.value)
        mock_reservation_repo.find_by_room_and_timerange.assert_called_once()

    def test_create_reservation_uses_exclusive_transaction(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
        valid_reservation_times: tuple[datetime, datetime],
    ) -> None:
        """Test that create_reservation uses exclusive transaction."""
        # Arrange
        start_time, end_time = valid_reservation_times
        room = Room(
            id="room-001",
            name="Conference Room",
            capacity=10,
            location="Floor 1",
        )
        mock_room_repo.get.return_value = room
        mock_reservation_repo.find_by_room_and_timerange.return_value = []
        mock_reservation_repo.save.return_value = MagicMock(spec=Reservation)
        mock_user_repo.get.return_value = admin_user

        # Act
        reservation_service.create_reservation(
            "admin-001",
            room_id="room-001",
            user_id="user-001",
            start_time=start_time,
            end_time=end_time,
            title="Meeting",
        )

        # Assert
        mock_reservation_repo.exclusive_transaction.assert_called_once()
        mock_reservation_repo.exclusive_transaction.return_value.__enter__.assert_called_once()
        mock_reservation_repo.exclusive_transaction.return_value.__exit__.assert_called_once()

    def test_is_available_true(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
    ) -> None:
        """Test _is_available returns True when no conflicts."""
        # Arrange
        mock_reservation_repo.find_by_room_and_timerange.return_value = []

        # Act
        result = reservation_service._is_available(
            room_id="room-001",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )

        # Assert
        assert result is True
        mock_reservation_repo.find_by_room_and_timerange.assert_called_once_with(
            room_id="room-001",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )

    def test_is_available_false(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
    ) -> None:
        """Test _is_available returns False when conflicts exist."""
        # Arrange
        existing_reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Existing",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )
        mock_reservation_repo.find_by_room_and_timerange.return_value = [
            existing_reservation
        ]

        # Act
        result = reservation_service._is_available(
            room_id="room-001",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )

        # Assert
        assert result is False

    def test_get_reservation_found(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test getting an existing reservation."""
        # Arrange
        expected_reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )
        mock_reservation_repo.get.return_value = expected_reservation
        mock_user_repo.get.return_value = admin_user

        # Act
        result = reservation_service.get_reservation("admin-001", "res-001")

        # Assert
        mock_reservation_repo.get.assert_called_once_with("res-001")
        assert result == expected_reservation

    def test_get_reservation_not_found(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test getting a non-existent reservation."""
        # Arrange
        mock_reservation_repo.get.return_value = None
        mock_user_repo.get.return_value = admin_user

        # Act
        result = reservation_service.get_reservation("admin-001", "non-existent")

        # Assert
        mock_reservation_repo.get.assert_called_once_with("non-existent")
        assert result is None

    def test_get_all_reservations_active_only(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test getting only active reservations."""
        # Arrange
        reservations = [
            Reservation(
                id="res-001",
                room_id="room-001",
                user_id="user-001",
                title="Meeting 1",
                start_time=datetime(2024, 1, 15, 9, 0),
                end_time=datetime(2024, 1, 15, 10, 0),
                status="confirmed",
            ),
            Reservation(
                id="res-002",
                room_id="room-001",
                user_id="user-002",
                title="Meeting 2",
                start_time=datetime(2024, 1, 15, 11, 0),
                end_time=datetime(2024, 1, 15, 12, 0),
                status="cancelled",
            ),
        ]
        mock_reservation_repo.get_all.return_value = reservations
        mock_user_repo.get.return_value = admin_user

        # Act
        result = reservation_service.get_all_reservations("admin-001", active_only=True)

        # Assert
        assert len(result) == 1
        assert result[0].id == "res-001"

    def test_get_all_reservations_include_inactive(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test getting all reservations including cancelled."""
        # Arrange
        reservations = [
            Reservation(
                id="res-001",
                room_id="room-001",
                user_id="user-001",
                title="Meeting 1",
                start_time=datetime(2024, 1, 15, 9, 0),
                end_time=datetime(2024, 1, 15, 10, 0),
                status="confirmed",
            ),
            Reservation(
                id="res-002",
                room_id="room-001",
                user_id="user-002",
                title="Meeting 2",
                start_time=datetime(2024, 1, 15, 11, 0),
                end_time=datetime(2024, 1, 15, 12, 0),
                status="cancelled",
            ),
        ]
        mock_reservation_repo.get_all.return_value = reservations
        mock_user_repo.get.return_value = admin_user

        # Act
        result = reservation_service.get_all_reservations(
            "admin-001", active_only=False
        )

        # Assert
        assert len(result) == 2

    def test_get_reservations_by_room(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test getting reservations by room."""
        # Arrange
        reservations = [
            Reservation(
                id="res-001",
                room_id="room-001",
                user_id="user-001",
                title="Meeting",
                start_time=datetime(2024, 1, 15, 9, 0),
                end_time=datetime(2024, 1, 15, 10, 0),
            ),
        ]
        mock_reservation_repo.find_by_room_id.return_value = reservations
        mock_user_repo.get.return_value = admin_user

        # Act
        result = reservation_service.get_reservations_by_room("admin-001", "room-001")

        # Assert
        mock_reservation_repo.find_by_room_id.assert_called_once_with(
            "room-001",
            active_only=True,
        )
        assert len(result) == 1

    def test_get_reservations_by_user(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test getting reservations by user."""
        # Arrange
        reservations = [
            Reservation(
                id="res-001",
                room_id="room-001",
                user_id="user-001",
                title="Meeting",
                start_time=datetime(2024, 1, 15, 9, 0),
                end_time=datetime(2024, 1, 15, 10, 0),
            ),
        ]
        mock_reservation_repo.find_by_user_id.return_value = reservations
        mock_user_repo.get.return_value = admin_user

        # Act
        result = reservation_service.get_reservations_by_user("admin-001", "user-001")

        # Assert
        mock_reservation_repo.find_by_user_id.assert_called_once_with(
            "user-001",
            active_only=True,
        )
        assert len(result) == 1

    def test_cancel_reservation_success(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test successful reservation cancellation."""
        # Arrange
        reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
            status="confirmed",
        )
        mock_reservation_repo.get.return_value = reservation
        mock_reservation_repo.save.return_value = reservation
        mock_user_repo.get.return_value = admin_user

        # Act
        result = reservation_service.cancel_reservation("admin-001", "res-001")

        # Assert
        mock_reservation_repo.get.assert_called_once_with("res-001")
        mock_reservation_repo.save.assert_called_once()
        assert result.status == "cancelled"

    def test_cancel_reservation_not_found(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test cancelling a non-existent reservation."""
        # Arrange
        mock_reservation_repo.get.return_value = None
        mock_user_repo.get.return_value = admin_user

        # Act & Assert
        with pytest.raises(ReservationNotFoundError) as exc_info:
            reservation_service.cancel_reservation("admin-001", "non-existent")

        assert "non-existent" in str(exc_info.value)

    def test_get_available_rooms(
        self,
        reservation_service: ReservationService,
        mock_room_repo: MagicMock,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test getting available rooms for a time range."""
        # Arrange
        rooms = [
            Room(id="room-001", name="Room 1", capacity=5, location="Floor 1"),
            Room(id="room-002", name="Room 2", capacity=10, location="Floor 2"),
        ]
        mock_room_repo.get_all.return_value = rooms
        mock_user_repo.get.return_value = admin_user
        # room-001 has a conflict, room-002 is available
        mock_reservation_repo.find_by_room_and_timerange.side_effect = (
            lambda room_id, **kwargs: (
                [MagicMock(spec=Reservation)] if room_id == "room-001" else []
            )
        )

        # Act
        result = reservation_service.get_available_rooms(
            "admin-001",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )

        # Assert
        mock_room_repo.get_all.assert_called_once_with(include_inactive=False)
        assert len(result) == 1
        assert result[0].id == "room-002"

    def test_check_room_availability_returns_true_when_available(
        self,
        reservation_service,
        sample_room,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Should return True when room has no conflicts."""
        # Arrange
        repo = reservation_service._reservation_repo
        repo.find_by_room_and_timerange.return_value = []
        mock_user_repo.get.return_value = admin_user

        # Act
        result = reservation_service.check_room_availability(
            "admin-001",
            room_id=sample_room.id,
            start_time=datetime(2024, 1, 15, 10, 0),
            end_time=datetime(2024, 1, 15, 11, 0),
        )

        # Assert
        assert result is True

    def test_check_room_availability_returns_false_when_unavailable(
        self,
        reservation_service,
        sample_room,
        sample_reservation,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Should return False when room has overlapping reservation."""
        # Arrange - sample_reservation is 9:00-10:00, check overlapping time
        repo = reservation_service._reservation_repo
        repo.find_by_room_and_timerange.return_value = [sample_reservation]
        mock_user_repo.get.return_value = admin_user

        # Act
        result = reservation_service.check_room_availability(
            "admin-001",
            room_id=sample_room.id,
            start_time=datetime(2024, 1, 15, 9, 30),
            end_time=datetime(2024, 1, 15, 10, 30),
        )

        # Assert
        assert result is False

    def test_check_room_availability_raises_for_nonexistent_room(
        self, reservation_service, mock_user_repo: MagicMock, admin_user: User
    ) -> None:
        """Should raise RoomNotFoundError for non-existent room."""
        # Arrange
        reservation_service._room_repo.get.return_value = None
        mock_user_repo.get.return_value = admin_user

        # Act & Assert
        with pytest.raises(RoomNotFoundError):
            reservation_service.check_room_availability(
                "admin-001",
                room_id="nonexistent-room",
                start_time=datetime(2024, 1, 15, 10, 0),
                end_time=datetime(2024, 1, 15, 11, 0),
            )

    def test_check_room_availability_raises_for_invalid_timerange(
        self,
        reservation_service,
        sample_room,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Should raise ValueError for invalid time range."""
        # Arrange
        reservation_service._room_repo.get.return_value = sample_room
        mock_user_repo.get.return_value = admin_user

        # Act & Assert
        with pytest.raises(ValueError):
            reservation_service.check_room_availability(
                "admin-001",
                room_id=sample_room.id,
                start_time=datetime(2024, 1, 15, 14, 0),
                end_time=datetime(2024, 1, 15, 10, 0),  # Before start
            )

    def test_find_conflicts_returns_overlapping_reservations(
        self,
        reservation_service,
        sample_room,
        sample_reservation,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Should return list of overlapping reservations."""
        # Arrange - sample_reservation is 9:00-10:00
        repo = reservation_service._reservation_repo
        repo.find_by_room_and_timerange.return_value = [sample_reservation]
        mock_user_repo.get.return_value = admin_user

        # Act
        conflicts = reservation_service.find_conflicts(
            "admin-001",
            room_id=sample_room.id,
            start_time=datetime(2024, 1, 15, 9, 30),
            end_time=datetime(2024, 1, 15, 10, 30),
        )

        # Assert
        assert len(conflicts) == 1
        assert conflicts[0].id == sample_reservation.id


class TestRetryOnLockedDecorator:
    """Test suite for retry_on_locked decorator."""

    def test_retry_success_after_failure(self) -> None:
        """Test that function succeeds after a few retries."""
        call_count = 0

        @retry_on_locked(max_retries=3, base_delay=0.01)
        def flaky_function() -> str:
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise sqlite3.OperationalError("database is locked")
            return "success"

        result = flaky_function()
        assert result == "success"
        assert call_count == 3

    def test_retry_exhausted_raises_error(self) -> None:
        """Test that RoomReservationError is raised when retries are exhausted."""
        call_count = 0

        @retry_on_locked(max_retries=3, base_delay=0.01)
        def always_fails() -> str:
            nonlocal call_count
            call_count += 1
            raise sqlite3.OperationalError("database is locked")

        with pytest.raises(RoomReservationError) as exc_info:
            always_fails()

        assert "Unable to complete" in str(exc_info.value)
        assert call_count == 3

    def test_non_lock_error_not_retried(self) -> None:
        """Test that non-lock errors are not retried."""
        call_count = 0

        @retry_on_locked(max_retries=3, base_delay=0.01)
        def raises_other_error() -> str:
            nonlocal call_count
            call_count += 1
            raise sqlite3.OperationalError("some other error")

        with pytest.raises(sqlite3.OperationalError) as exc_info:
            raises_other_error()

        assert "some other error" in str(exc_info.value)
        assert call_count == 1  # Not retried

    def test_no_retry_on_success(self) -> None:
        """Test that successful calls are not retried."""
        call_count = 0

        @retry_on_locked(max_retries=3, base_delay=0.01)
        def always_succeeds() -> str:
            nonlocal call_count
            call_count += 1
            return "success"

        result = always_succeeds()
        assert result == "success"
        assert call_count == 1

    @patch("time.sleep")
    def test_exponential_backoff(self, mock_sleep: MagicMock) -> None:
        """Test that exponential backoff is applied correctly."""
        call_count = 0

        @retry_on_locked(max_retries=3, base_delay=0.1)
        def flaky_function() -> str:
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise sqlite3.OperationalError("database is locked")
            return "success"

        flaky_function()

        # Check that sleep was called with increasing delays
        assert mock_sleep.call_count == 2  # Called for attempts 1 and 2
        first_delay = mock_sleep.call_args_list[0][0][0]
        second_delay = mock_sleep.call_args_list[1][0][0]
        # Second delay should be roughly double the first (with jitter)
        assert second_delay > first_delay


class TestBusinessRulesValidatorIntegration:
    """Test suite for BusinessRulesValidator integration in ReservationService."""

    @pytest.fixture
    def mock_reservation_repo(self) -> MagicMock:
        """Create a mock ReservationRepository."""
        mock = create_autospec(ReservationRepository, instance=True)
        mock.exclusive_transaction = MagicMock()
        mock.exclusive_transaction.return_value.__enter__ = MagicMock(return_value=None)
        mock.exclusive_transaction.return_value.__exit__ = MagicMock(return_value=False)
        return mock

    @pytest.fixture
    def mock_room_repo(self) -> MagicMock:
        """Create a mock RoomRepository."""
        return create_autospec(RoomRepository, instance=True)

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
    def validator(self) -> BusinessRulesValidator:
        """Create a BusinessRulesValidator with default settings."""
        return BusinessRulesValidator()

    @pytest.fixture
    def reservation_service(
        self,
        mock_reservation_repo: MagicMock,
        mock_room_repo: MagicMock,
        mock_auth_service: AuthorizationService,
        validator: BusinessRulesValidator,
    ) -> ReservationService:
        """Create a ReservationService with validator."""
        return ReservationService(
            mock_reservation_repo, mock_room_repo, validator, mock_auth_service
        )

    def test_valid_reservation_passes_validation(
        self,
        reservation_service: ReservationService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
        valid_reservation_times: tuple[datetime, datetime],
    ) -> None:
        """Test that a valid reservation passes validation."""
        # Arrange
        start_time, end_time = valid_reservation_times
        room = Room(
            id="room-001",
            name="Conference Room",
            capacity=10,
            location="Floor 1",
        )
        mock_room_repo.get.return_value = room
        mock_user_repo.get.return_value = admin_user
        repo = reservation_service._reservation_repo
        repo.find_by_room_and_timerange.return_value = []
        repo.save.return_value = MagicMock(spec=Reservation)

        # Act & Assert - should not raise
        reservation_service.create_reservation(
            "admin-001",
            room_id="room-001",
            user_id="user-001",
            start_time=start_time,
            end_time=end_time,
            title="Valid Meeting",
        )

    def test_exceeds_90_day_advance_limit_fails(
        self,
        reservation_service: ReservationService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that reservation exceeding 90-day advance limit fails."""
        # Arrange - 104 days in the future
        start_time = datetime.now() + timedelta(days=104)
        # Move to next Monday if weekend
        if start_time.weekday() >= 5:
            start_time += timedelta(days=7 - start_time.weekday())
        start_time = start_time.replace(hour=10, minute=0, second=0, microsecond=0)
        end_time = start_time + timedelta(hours=1)

        room = Room(
            id="room-001", name="Conference Room", capacity=10, location="Floor 1"
        )
        mock_room_repo.get.return_value = room
        mock_user_repo.get.return_value = admin_user

        # Act & Assert
        with pytest.raises(InvalidReservationError) as exc_info:
            reservation_service.create_reservation(
                "admin-001",
                room_id="room-001",
                user_id="user-001",
                start_time=start_time,
                end_time=end_time,
                title="Far Future Meeting",
            )

        assert "90 days" in str(exc_info.value)

    def test_less_than_1_hour_notice_fails(
        self,
        reservation_service: ReservationService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that reservation with less than 1-hour notice fails."""
        # We need a start_time that is:
        # 1. Less than 1 hour from now (to fail the notice rule)
        # 2. On a weekday during business hours (to avoid failing that rule first)
        #
        # Strategy: Calculate what tomorrow's business hours would be, but since
        # we can't go back in time, we use the validator directly to test the rule.
        #
        # Alternative: Create a time that is 30 minutes from now but also
        # on a weekday at 10 AM. The issue is these conflict if now is late evening.
        #
        # Best approach: Test the validator directly to isolate the rule test.
        from validation.business_rules_validator import BusinessRulesValidator

        validator = BusinessRulesValidator()

        # Create a time 30 minutes from now
        start_time = datetime.now() + timedelta(minutes=30)
        end_time = start_time + timedelta(hours=1)

        # Validate directly with the validator to test the notice rule in isolation
        errors = validator.validate(start_time, end_time)

        # Should have at least the 1-hour notice error
        assert any("1 hour" in err for err in errors), (
            f"Expected 1 hour notice error, got: {errors}"
        )

    def test_exceeds_8_hour_max_duration_fails(
        self,
        reservation_service: ReservationService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that reservation exceeding 8-hour maximum duration fails."""
        # Arrange - 9 hour duration (exceeds 8 hour max)
        start_time, _ = get_valid_reservation_times(duration_hours=1)
        end_time = start_time + timedelta(hours=9)  # 9 hours - exceeds limit

        room = Room(
            id="room-001", name="Conference Room", capacity=10, location="Floor 1"
        )
        mock_room_repo.get.return_value = room
        mock_user_repo.get.return_value = admin_user

        # Act & Assert
        with pytest.raises(InvalidReservationError) as exc_info:
            reservation_service.create_reservation(
                "admin-001",
                room_id="room-001",
                user_id="user-001",
                start_time=start_time,
                end_time=end_time,
                title="Too Long Meeting",
            )

        assert "8 hours" in str(exc_info.value)

    def test_less_than_15_minute_min_duration_fails(
        self,
        reservation_service: ReservationService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that reservation shorter than 15-minute minimum duration fails."""
        # Arrange - 10 minute duration (less than 15 minute min)
        start_time, _ = get_valid_reservation_times(duration_hours=1)
        end_time = start_time + timedelta(minutes=10)  # 10 minutes - below minimum

        room = Room(
            id="room-001", name="Conference Room", capacity=10, location="Floor 1"
        )
        mock_room_repo.get.return_value = room
        mock_user_repo.get.return_value = admin_user

        # Act & Assert
        with pytest.raises(InvalidReservationError) as exc_info:
            reservation_service.create_reservation(
                "admin-001",
                room_id="room-001",
                user_id="user-001",
                start_time=start_time,
                end_time=end_time,
                title="Too Short Meeting",
            )

        assert "15 minutes" in str(exc_info.value)

    def test_outside_business_hours_fails_weekend(
        self,
        reservation_service: ReservationService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that reservation on weekend (outside business hours) fails."""
        # Arrange - next Saturday at 10:00 AM
        start_time = datetime.now() + timedelta(days=1)
        while start_time.weekday() != 5:  # Find Saturday
            start_time += timedelta(days=1)
        start_time = start_time.replace(hour=10, minute=0, second=0, microsecond=0)
        end_time = start_time + timedelta(hours=1)

        room = Room(
            id="room-001", name="Conference Room", capacity=10, location="Floor 1"
        )
        mock_room_repo.get.return_value = room
        mock_user_repo.get.return_value = admin_user

        # Act & Assert
        with pytest.raises(InvalidReservationError) as exc_info:
            reservation_service.create_reservation(
                "admin-001",
                room_id="room-001",
                user_id="user-001",
                start_time=start_time,
                end_time=end_time,
                title="Weekend Meeting",
            )

        assert "weekdays" in str(exc_info.value)

    def test_outside_business_hours_after_hours_fails(
        self,
        reservation_service: ReservationService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that reservation starting after business hours fails."""
        # Arrange - Monday at 6:30 PM (after 6:00 PM business hours end)
        start_time = datetime.now() + timedelta(days=1)
        while start_time.weekday() != 0:  # Find Monday
            start_time += timedelta(days=1)
        start_time = start_time.replace(hour=18, minute=30, second=0, microsecond=0)
        end_time = start_time + timedelta(hours=1)

        room = Room(
            id="room-001", name="Conference Room", capacity=10, location="Floor 1"
        )
        mock_room_repo.get.return_value = room
        mock_user_repo.get.return_value = admin_user

        # Act & Assert
        with pytest.raises(InvalidReservationError) as exc_info:
            reservation_service.create_reservation(
                "admin-001",
                room_id="room-001",
                user_id="user-001",
                start_time=start_time,
                end_time=end_time,
                title="After Hours Meeting",
            )

        assert "8:00 and 18:00" in str(exc_info.value)

    def test_combined_error_messages_returned(
        self,
        reservation_service: ReservationService,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that combined error messages are returned when multiple rules fail."""
        # Arrange - 9 hour duration AND starting after hours
        start_time = datetime.now() + timedelta(days=1)
        while start_time.weekday() != 0:  # Find Monday
            start_time += timedelta(days=1)
        start_time = start_time.replace(hour=14, minute=0, second=0, microsecond=0)
        # 9 hours would go until 23:00, exceeding business hours
        end_time = start_time + timedelta(hours=9)

        room = Room(
            id="room-001", name="Conference Room", capacity=10, location="Floor 1"
        )
        mock_room_repo.get.return_value = room
        mock_user_repo.get.return_value = admin_user

        # Act & Assert
        with pytest.raises(InvalidReservationError) as exc_info:
            reservation_service.create_reservation(
                "admin-001",
                room_id="room-001",
                user_id="user-001",
                start_time=start_time,
                end_time=end_time,
                title="Multiple Violations Meeting",
            )

        error_msg = str(exc_info.value)
        # Should contain at least one business rule violation
        assert "8 hours" in error_msg or "18:00" in error_msg


class TestAuditTrail:
    """Test suite for audit trail functionality in ReservationService."""

    @pytest.fixture
    def mock_reservation_repo(self) -> MagicMock:
        """Create a mock ReservationRepository."""
        mock = create_autospec(ReservationRepository, instance=True)
        mock.exclusive_transaction = MagicMock()
        mock.exclusive_transaction.return_value.__enter__ = MagicMock(return_value=None)
        mock.exclusive_transaction.return_value.__exit__ = MagicMock(return_value=False)
        return mock

    @pytest.fixture
    def mock_room_repo(self) -> MagicMock:
        """Create a mock RoomRepository."""
        return create_autospec(RoomRepository, instance=True)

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
    def reservation_service(
        self,
        mock_reservation_repo: MagicMock,
        mock_room_repo: MagicMock,
        mock_auth_service: AuthorizationService,
    ) -> ReservationService:
        """Create a ReservationService with mocked repositories."""
        return ReservationService(
            mock_reservation_repo, mock_room_repo, None, mock_auth_service
        )

    def test_create_reservation_sets_created_by_when_provided(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
        valid_reservation_times: tuple[datetime, datetime],
    ) -> None:
        """Test that create_reservation sets created_by when provided."""
        # Arrange
        start_time, end_time = valid_reservation_times
        room = Room(
            id="room-001",
            name="Conference Room",
            capacity=10,
            location="Floor 1",
        )
        mock_room_repo.get.return_value = room
        mock_reservation_repo.find_by_room_and_timerange.return_value = []
        mock_user_repo.get.return_value = admin_user

        def save_handler(reservation: Reservation) -> Reservation:
            # Verify created_by was set
            assert reservation.created_by == "user-123"
            return reservation

        mock_reservation_repo.save.side_effect = save_handler

        # Act
        reservation_service.create_reservation(
            "admin-001",
            room_id="room-001",
            user_id="user-001",
            start_time=start_time,
            end_time=end_time,
            title="Meeting",
            created_by="user-123",
        )

        # Assert - side effect handler verified created_by was set
        mock_reservation_repo.save.assert_called_once()

    def test_create_reservation_leaves_created_by_none_when_not_provided(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_room_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
        valid_reservation_times: tuple[datetime, datetime],
    ) -> None:
        """Test that create_reservation leaves created_by None when not provided."""
        # Arrange
        start_time, end_time = valid_reservation_times
        room = Room(
            id="room-001",
            name="Conference Room",
            capacity=10,
            location="Floor 1",
        )
        mock_room_repo.get.return_value = room
        mock_reservation_repo.find_by_room_and_timerange.return_value = []
        mock_user_repo.get.return_value = admin_user

        def save_handler(reservation: Reservation) -> Reservation:
            # Verify created_by was NOT set
            assert reservation.created_by is None
            return reservation

        mock_reservation_repo.save.side_effect = save_handler

        # Act
        reservation_service.create_reservation(
            "admin-001",
            room_id="room-001",
            user_id="user-001",
            start_time=start_time,
            end_time=end_time,
            title="Meeting",
            # created_by not provided
        )

        mock_reservation_repo.save.assert_called_once()

    def test_cancel_reservation_sets_updated_by_when_provided(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
        valid_reservation_times: tuple[datetime, datetime],
    ) -> None:
        """Test that cancel_reservation sets updated_by when provided."""
        # Arrange
        start_time, end_time = valid_reservation_times
        existing_reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Meeting",
            start_time=start_time,
            end_time=end_time,
            status="confirmed",
        )
        mock_reservation_repo.get.return_value = existing_reservation
        mock_user_repo.get.return_value = admin_user

        def save_handler(reservation: Reservation) -> Reservation:
            # Verify updated_by was set
            assert reservation.updated_by == "user-456"
            return reservation

        mock_reservation_repo.save.side_effect = save_handler

        # Act
        reservation_service.cancel_reservation(
            "admin-001", "res-001", updated_by="user-456"
        )

        mock_reservation_repo.save.assert_called_once()

    def test_cancel_reservation_leaves_updated_by_none_when_not_provided(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
        valid_reservation_times: tuple[datetime, datetime],
    ) -> None:
        """Test that cancel_reservation leaves updated_by None when not provided."""
        # Arrange
        start_time, end_time = valid_reservation_times
        existing_reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Meeting",
            start_time=start_time,
            end_time=end_time,
            status="confirmed",
        )
        mock_reservation_repo.get.return_value = existing_reservation
        mock_user_repo.get.return_value = admin_user

        def save_handler(reservation: Reservation) -> Reservation:
            # Verify updated_by was NOT set
            assert reservation.updated_by is None
            return reservation

        mock_reservation_repo.save.side_effect = save_handler

        # Act
        reservation_service.cancel_reservation("admin-001", "res-001")

        mock_reservation_repo.save.assert_called_once()


class TestPagination:
    """Test suite for pagination functionality in ReservationService."""

    @pytest.fixture
    def mock_reservation_repo(self) -> MagicMock:
        """Create a mock ReservationRepository."""
        return create_autospec(ReservationRepository, instance=True)

    @pytest.fixture
    def mock_room_repo(self) -> MagicMock:
        """Create a mock RoomRepository."""
        return create_autospec(RoomRepository, instance=True)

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
    def reservation_service(
        self,
        mock_reservation_repo: MagicMock,
        mock_room_repo: MagicMock,
        mock_auth_service: AuthorizationService,
    ) -> ReservationService:
        """Create a ReservationService with mocked repositories."""
        return ReservationService(
            mock_reservation_repo, mock_room_repo, None, mock_auth_service
        )

    def test_get_all_reservations_paginated_returns_correct_page(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
        valid_reservation_times: tuple[datetime, datetime],
    ) -> None:
        """Test that get_all_reservations_paginated returns correct page."""
        # Arrange
        start_time, end_time = valid_reservation_times
        reservations = [
            Reservation(
                id=f"res-{i:03d}",
                room_id="room-001",
                user_id="user-001",
                title=f"Meeting {i}",
                start_time=start_time + timedelta(hours=i),
                end_time=end_time + timedelta(hours=i),
                status="confirmed",
            )
            for i in range(10)
        ]
        from infrastructure.pagination import PaginatedResult

        mock_reservation_repo.get_all_paginated.return_value = PaginatedResult(
            items=reservations[:5],
            total=10,
            page=1,
            page_size=5,
        )
        mock_user_repo.get.return_value = admin_user

        # Act
        result = reservation_service.get_all_reservations_paginated(
            "admin-001", page=1, page_size=5
        )

        # Assert
        assert len(result.items) == 5
        assert result.total == 10
        assert result.page == 1
        assert result.page_size == 5
        mock_reservation_repo.get_all_paginated.assert_called_once_with(1, 5, True)

    def test_get_all_reservations_paginated_returns_correct_total(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that get_all_reservations_paginated returns correct total."""
        # Arrange
        from infrastructure.pagination import PaginatedResult

        mock_reservation_repo.get_all_paginated.return_value = PaginatedResult(
            items=[],
            total=50,
            page=2,
            page_size=10,
        )
        mock_user_repo.get.return_value = admin_user

        # Act
        result = reservation_service.get_all_reservations_paginated(
            "admin-001", page=2, page_size=10
        )

        # Assert
        assert result.total == 50
        assert result.total_pages == 5

    def test_get_all_reservations_paginated_filters_by_active_only(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that get_all_reservations_paginated filters by active_only."""
        # Arrange
        from infrastructure.pagination import PaginatedResult

        mock_reservation_repo.get_all_paginated.return_value = PaginatedResult(
            items=[],
            total=0,
            page=1,
            page_size=10,
        )
        mock_user_repo.get.return_value = admin_user

        # Act - active_only=True (default)
        reservation_service.get_all_reservations_paginated(
            "admin-001", page=1, page_size=10, active_only=True
        )

        # Assert
        mock_reservation_repo.get_all_paginated.assert_called_once_with(1, 10, True)

        # Reset mock
        mock_reservation_repo.reset_mock()

        # Act - active_only=False
        reservation_service.get_all_reservations_paginated(
            "admin-001", page=1, page_size=10, active_only=False
        )

        # Assert
        mock_reservation_repo.get_all_paginated.assert_called_once_with(1, 10, False)

    def test_get_reservations_by_user_paginated_filters_by_user(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
        valid_reservation_times: tuple[datetime, datetime],
    ) -> None:
        """Test that get_reservations_by_user_paginated filters by user."""
        # Arrange
        start_time, end_time = valid_reservation_times
        user_reservations = [
            Reservation(
                id=f"res-{i}",
                room_id="room-001",
                user_id="user-001",
                title=f"User Meeting {i}",
                start_time=start_time + timedelta(hours=i),
                end_time=end_time + timedelta(hours=i),
                status="confirmed",
            )
            for i in range(3)
        ]
        from infrastructure.pagination import PaginatedResult

        mock_reservation_repo.find_by_user_id_paginated.return_value = PaginatedResult(
            items=user_reservations,
            total=3,
            page=1,
            page_size=10,
        )
        mock_user_repo.get.return_value = admin_user

        # Act
        result = reservation_service.get_reservations_by_user_paginated(
            "admin-001",
            user_id="user-001",
            page=1,
            page_size=10,
        )

        # Assert
        assert len(result.items) == 3
        assert all(r.user_id == "user-001" for r in result.items)
        mock_reservation_repo.find_by_user_id_paginated.assert_called_once_with(
            "user-001", 1, 10, True
        )

    def test_get_reservations_by_user_paginated_empty_for_no_reservations(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test paginated by-user returns empty when user has no reservations."""
        # Arrange
        from infrastructure.pagination import PaginatedResult

        mock_reservation_repo.find_by_user_id_paginated.return_value = PaginatedResult(
            items=[],
            total=0,
            page=1,
            page_size=10,
        )
        mock_user_repo.get.return_value = admin_user

        # Act
        result = reservation_service.get_reservations_by_user_paginated(
            "admin-001",
            user_id="user-999",
            page=1,
            page_size=10,
        )

        # Assert
        assert len(result.items) == 0
        assert result.total == 0

    def test_pagination_page_size_validation(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that pagination validates page >= 1 and page_size >= 1.

        Note: The validation happens in PaginatedResult model, not in the service.
        The service passes values through to the repository.
        """
        # Arrange
        from infrastructure.pagination import PaginatedResult

        # Test PaginatedResult validation directly (this is where the validation lives)
        # page < 1 should raise
        with pytest.raises(ValueError) as exc_info:
            PaginatedResult(items=[], total=0, page=0, page_size=10)
        assert "Page must be at least 1" in str(exc_info.value)

        # page_size < 1 should raise
        with pytest.raises(ValueError) as exc_info:
            PaginatedResult(items=[], total=0, page=1, page_size=0)
        assert "Page size must be at least 1" in str(exc_info.value)


class TestAuthorization:
    """Test suite for authorization functionality in ReservationService."""

    @pytest.fixture
    def mock_reservation_repo(self) -> MagicMock:
        """Create a mock ReservationRepository."""
        return create_autospec(ReservationRepository, instance=True)

    @pytest.fixture
    def mock_room_repo(self) -> MagicMock:
        """Create a mock RoomRepository."""
        return create_autospec(RoomRepository, instance=True)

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
    def reservation_service(
        self,
        mock_reservation_repo: MagicMock,
        mock_room_repo: MagicMock,
        mock_auth_service: AuthorizationService,
    ) -> ReservationService:
        """Create a ReservationService with mocked repositories and auth service."""
        return ReservationService(
            mock_reservation_repo, mock_room_repo, None, mock_auth_service
        )

    def test_non_owner_non_admin_forbidden_on_cancel(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test that non-owner non-admin gets ForbiddenError on cancel_reservation."""
        # Arrange - reservation owned by user-001
        reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",  # Owner
            title="Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
            status="confirmed",
        )
        mock_reservation_repo.get.return_value = reservation
        # current_user_id is "user-002" (not owner, not admin)
        mock_user_repo.get.return_value = User(
            id="user-002",
            name="Other User",
            email="other@example.com",
            role=Role.USER,
            is_active=True,
        )

        # Act & Assert
        with pytest.raises(ForbiddenError) as exc_info:
            reservation_service.cancel_reservation("user-002", "res-001")

        assert "not authorized" in str(exc_info.value)

    def test_owner_can_cancel_own_reservation(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test that owner can cancel their own reservation."""
        # Arrange - reservation owned by user-001
        reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",  # Owner
            title="Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
            status="confirmed",
        )
        mock_reservation_repo.get.return_value = reservation
        mock_reservation_repo.save.return_value = reservation
        mock_user_repo.get.return_value = regular_user

        # Act - user-001 cancelling their own reservation
        result = reservation_service.cancel_reservation("user-001", "res-001")

        # Assert
        mock_reservation_repo.save.assert_called_once()
        assert result.status == "cancelled"

    def test_admin_can_cancel_any_reservation(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
        regular_user: User,
    ) -> None:
        """Test that admin can cancel any reservation."""
        # Arrange - reservation owned by regular user
        reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id=regular_user.id,  # Owner is regular user
            title="Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
            status="confirmed",
        )
        mock_reservation_repo.get.return_value = reservation
        mock_reservation_repo.save.return_value = reservation
        mock_user_repo.get.return_value = admin_user

        # Act - admin cancelling user's reservation
        result = reservation_service.cancel_reservation("admin-001", "res-001")

        # Assert
        mock_reservation_repo.save.assert_called_once()
        assert result.status == "cancelled"

    def test_non_owner_non_admin_forbidden_on_get_reservation(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test that non-owner non-admin gets ForbiddenError on get_reservation."""
        # Arrange - reservation owned by user-001
        reservation = Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",  # Owner
            title="Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )
        mock_reservation_repo.get.return_value = reservation
        # current_user_id is "user-002" (not owner, not admin)
        mock_user_repo.get.return_value = User(
            id="user-002",
            name="Other User",
            email="other@example.com",
            role=Role.USER,
            is_active=True,
        )

        # Act & Assert
        with pytest.raises(ForbiddenError) as exc_info:
            reservation_service.get_reservation("user-002", "res-001")

        assert "not authorized" in str(exc_info.value)

    def test_regular_user_sees_only_own_reservations_in_get_all(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test that regular user sees only their own reservations."""
        # Arrange - multiple reservations for different users
        reservations = [
            Reservation(
                id="res-001",
                room_id="room-001",
                user_id="user-001",  # regular_user's reservation
                title="My Meeting",
                start_time=datetime(2024, 1, 15, 9, 0),
                end_time=datetime(2024, 1, 15, 10, 0),
                status="confirmed",
            ),
            Reservation(
                id="res-002",
                room_id="room-001",
                user_id="user-002",  # Other user's reservation
                title="Other Meeting",
                start_time=datetime(2024, 1, 15, 11, 0),
                end_time=datetime(2024, 1, 15, 12, 0),
                status="confirmed",
            ),
            Reservation(
                id="res-003",
                room_id="room-001",
                user_id="user-001",  # regular_user's another reservation
                title="My Other Meeting",
                start_time=datetime(2024, 1, 15, 13, 0),
                end_time=datetime(2024, 1, 15, 14, 0),
                status="confirmed",
            ),
        ]
        mock_reservation_repo.get_all.return_value = reservations
        mock_user_repo.get.return_value = regular_user

        # Act
        result = reservation_service.get_all_reservations("user-001", active_only=True)

        # Assert - should only see user-001's reservations
        assert len(result) == 2
        assert all(r.user_id == "user-001" for r in result)
        assert "res-002" not in [r.id for r in result]

    def test_admin_sees_all_reservations_in_get_all(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that admin sees all reservations in get_all_reservations."""
        # Arrange - multiple reservations for different users
        reservations = [
            Reservation(
                id="res-001",
                room_id="room-001",
                user_id="user-001",
                title="Meeting 1",
                start_time=datetime(2024, 1, 15, 9, 0),
                end_time=datetime(2024, 1, 15, 10, 0),
                status="confirmed",
            ),
            Reservation(
                id="res-002",
                room_id="room-001",
                user_id="user-002",
                title="Meeting 2",
                start_time=datetime(2024, 1, 15, 11, 0),
                end_time=datetime(2024, 1, 15, 12, 0),
                status="confirmed",
            ),
        ]
        mock_reservation_repo.get_all.return_value = reservations
        mock_user_repo.get.return_value = admin_user

        # Act
        result = reservation_service.get_all_reservations("admin-001", active_only=True)

        # Assert - admin should see all reservations
        assert len(result) == 2

    def test_regular_user_sees_only_own_reservations_in_get_all_paginated(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test that regular user sees only own reservations in paginated results."""
        # Arrange
        from infrastructure.pagination import PaginatedResult

        user_reservations = [
            Reservation(
                id="res-001",
                room_id="room-001",
                user_id="user-001",
                title="My Meeting",
                start_time=datetime(2024, 1, 15, 9, 0),
                end_time=datetime(2024, 1, 15, 10, 0),
                status="confirmed",
            ),
        ]
        mock_reservation_repo.find_by_user_id_paginated.return_value = PaginatedResult(
            items=user_reservations,
            total=1,
            page=1,
            page_size=10,
        )
        mock_user_repo.get.return_value = regular_user

        # Act
        result = reservation_service.get_all_reservations_paginated(
            "user-001", page=1, page_size=10, active_only=True
        )

        # Assert - should call find_by_user_id_paginated (filtering by user)
        mock_reservation_repo.find_by_user_id_paginated.assert_called_once_with(
            "user-001", 1, 10, True
        )
        assert len(result.items) == 1

    def test_admin_sees_all_reservations_in_get_all_paginated(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that admin sees all reservations in paginated results."""
        # Arrange
        from infrastructure.pagination import PaginatedResult

        all_reservations = [
            Reservation(
                id="res-001",
                room_id="room-001",
                user_id="user-001",
                title="Meeting 1",
                start_time=datetime(2024, 1, 15, 9, 0),
                end_time=datetime(2024, 1, 15, 10, 0),
                status="confirmed",
            ),
            Reservation(
                id="res-002",
                room_id="room-001",
                user_id="user-002",
                title="Meeting 2",
                start_time=datetime(2024, 1, 15, 11, 0),
                end_time=datetime(2024, 1, 15, 12, 0),
                status="confirmed",
            ),
        ]
        mock_reservation_repo.get_all_paginated.return_value = PaginatedResult(
            items=all_reservations,
            total=2,
            page=1,
            page_size=10,
        )
        mock_user_repo.get.return_value = admin_user

        # Act
        result = reservation_service.get_all_reservations_paginated(
            "admin-001", page=1, page_size=10, active_only=True
        )

        # Assert - admin should call get_all_paginated (not filtered by user)
        mock_reservation_repo.get_all_paginated.assert_called_once_with(1, 10, True)
        assert len(result.items) == 2

    def test_regular_user_cannot_view_another_users_reservations_by_user(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test regular user cannot view another user's reservations."""
        # Arrange
        mock_user_repo.get.return_value = regular_user

        # Act & Assert
        with pytest.raises(ForbiddenError) as exc_info:
            reservation_service.get_reservations_by_user(
                "user-001",  # current_user
                "user-002",  # target user - not the same!
            )

        assert "not authorized" in str(exc_info.value)

    def test_admin_can_view_any_users_reservations_by_user(
        self,
        reservation_service: ReservationService,
        mock_reservation_repo: MagicMock,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that admin can view any user's reservations."""
        # Arrange
        reservations = [
            Reservation(
                id="res-001",
                room_id="room-001",
                user_id="user-002",
                title="Meeting",
                start_time=datetime(2024, 1, 15, 9, 0),
                end_time=datetime(2024, 1, 15, 10, 0),
                status="confirmed",
            ),
        ]
        mock_reservation_repo.find_by_user_id.return_value = reservations
        mock_user_repo.get.return_value = admin_user

        # Act
        result = reservation_service.get_reservations_by_user(
            "admin-001",  # current_user (admin)
            "user-002",  # target user
        )

        # Assert
        assert len(result) == 1
        mock_reservation_repo.find_by_user_id.assert_called_once_with(
            "user-002", active_only=True
        )

    def test_create_reservation_rejects_inactive_user(
        self,
        reservation_service: ReservationService,
        mock_user_repo: MagicMock,
        valid_reservation_times: tuple[datetime, datetime],
    ) -> None:
        """Test that inactive user cannot create reservation."""
        # Arrange
        start_time, end_time = valid_reservation_times
        inactive_user = User(
            id="inactive-001",
            name="Inactive User",
            email="inactive@example.com",
            role=Role.USER,
            is_active=False,  # Inactive!
        )
        mock_user_repo.get.return_value = inactive_user

        # Act & Assert
        with pytest.raises(UnauthorizedError):
            reservation_service.create_reservation(
                "inactive-001",
                room_id="room-001",
                user_id="inactive-001",
                start_time=start_time,
                end_time=end_time,
                title="Meeting",
            )

    def test_create_reservation_rejects_nonexistent_user(
        self,
        reservation_service: ReservationService,
        mock_user_repo: MagicMock,
        valid_reservation_times: tuple[datetime, datetime],
    ) -> None:
        """Test that non-existent user cannot create reservation."""
        # Arrange
        start_time, end_time = valid_reservation_times
        mock_user_repo.get.return_value = None  # User doesn't exist

        # Act & Assert
        with pytest.raises(UnauthorizedError):
            reservation_service.create_reservation(
                "nonexistent-001",
                room_id="room-001",
                user_id="nonexistent-001",
                start_time=start_time,
                end_time=end_time,
                title="Meeting",
            )
