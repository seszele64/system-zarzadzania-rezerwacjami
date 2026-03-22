"""Unit tests for AuthorizationService.

This module tests the AuthorizationService class to verify permission
checking logic based on user roles and ownership.
"""

from __future__ import annotations

from unittest.mock import MagicMock, create_autospec

import pytest

from models.role import Role
from models.user import User
from repositories import UserRepository
from services.authorization_service import AuthorizationService


class TestAuthorizationService:
    """Test suite for AuthorizationService."""

    def test_raises_type_error_without_user_repo(self) -> None:
        """Test that TypeError is raised when UserRepository is not provided."""
        with pytest.raises(TypeError):
            AuthorizationService(None)  # type: ignore

    @pytest.fixture
    def mock_user_repo(self) -> MagicMock:
        """Create a mock UserRepository."""
        return create_autospec(UserRepository, instance=True)

    @pytest.fixture
    def auth_service(self, mock_user_repo: MagicMock) -> AuthorizationService:
        """Create an AuthorizationService with mocked repository."""
        return AuthorizationService(mock_user_repo)

    @pytest.fixture
    def admin_user(self) -> User:
        """Create a sample admin user."""
        return User(
            id="admin-001",
            name="Admin User",
            email="admin@example.com",
            role=Role.ADMIN,
            is_active=True,
        )

    @pytest.fixture
    def regular_user(self) -> User:
        """Create a sample regular user."""
        return User(
            id="user-001",
            name="Regular User",
            email="user@example.com",
            role=Role.USER,
            is_active=True,
        )

    @pytest.fixture
    def inactive_user(self) -> User:
        """Create a sample inactive user."""
        return User(
            id="inactive-001",
            name="Inactive User",
            email="inactive@example.com",
            role=Role.USER,
            is_active=False,
        )


class TestIsAdmin(TestAuthorizationService):
    """Test suite for is_admin method."""

    def test_is_admin_returns_true_for_admin_user(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test is_admin returns True for admin user."""
        mock_user_repo.get.return_value = admin_user

        result = auth_service.is_admin("admin-001")

        assert result is True
        mock_user_repo.get.assert_called_once_with("admin-001")

    def test_is_admin_returns_false_for_regular_user(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test is_admin returns False for regular user."""
        mock_user_repo.get.return_value = regular_user

        result = auth_service.is_admin("user-001")

        assert result is False
        mock_user_repo.get.assert_called_once_with("user-001")

    def test_is_admin_returns_false_for_non_existent_user(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
    ) -> None:
        """Test is_admin returns False for non-existent user."""
        mock_user_repo.get.return_value = None

        result = auth_service.is_admin("non-existent")

        assert result is False
        mock_user_repo.get.assert_called_once_with("non-existent")


class TestIsActiveUser(TestAuthorizationService):
    """Test suite for is_active_user method."""

    def test_is_active_user_returns_true_for_active_user(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test is_active_user returns True for active user."""
        mock_user_repo.get.return_value = regular_user

        result = auth_service.is_active_user("user-001")

        assert result is True
        mock_user_repo.get.assert_called_once_with("user-001")

    def test_is_active_user_returns_true_for_active_admin(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test is_active_user returns True for active admin."""
        mock_user_repo.get.return_value = admin_user

        result = auth_service.is_active_user("admin-001")

        assert result is True

    def test_is_active_user_returns_false_for_inactive_user(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        inactive_user: User,
    ) -> None:
        """Test is_active_user returns False for inactive user."""
        mock_user_repo.get.return_value = inactive_user

        result = auth_service.is_active_user("inactive-001")

        assert result is False
        mock_user_repo.get.assert_called_once_with("inactive-001")

    def test_is_active_user_returns_false_for_non_existent_user(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
    ) -> None:
        """Test is_active_user returns False for non-existent user."""
        mock_user_repo.get.return_value = None

        result = auth_service.is_active_user("non-existent")

        assert result is False
        mock_user_repo.get.assert_called_once_with("non-existent")


class TestCanManageRooms(TestAuthorizationService):
    """Test suite for can_manage_rooms method."""

    def test_can_manage_rooms_returns_true_for_admin(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test can_manage_rooms returns True for admin."""
        mock_user_repo.get.return_value = admin_user

        result = auth_service.can_manage_rooms("admin-001")

        assert result is True

    def test_can_manage_rooms_returns_false_for_regular_user(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test can_manage_rooms returns False for regular user."""
        mock_user_repo.get.return_value = regular_user

        result = auth_service.can_manage_rooms("user-001")

        assert result is False

    def test_can_manage_rooms_returns_false_for_non_existent_user(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
    ) -> None:
        """Test can_manage_rooms returns False for non-existent user."""
        mock_user_repo.get.return_value = None

        result = auth_service.can_manage_rooms("non-existent")

        assert result is False


class TestCanManageReservation(TestAuthorizationService):
    """Test suite for can_manage_reservation method."""

    def test_can_manage_reservation_returns_true_for_admin(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test can_manage_reservation returns True for admin on any reservation."""
        mock_user_repo.get.return_value = admin_user

        result = auth_service.can_manage_reservation("admin-001", "user-001")

        assert result is True

    def test_can_manage_reservation_returns_true_for_owner(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test can_manage_reservation returns True for reservation owner."""
        mock_user_repo.get.return_value = regular_user

        result = auth_service.can_manage_reservation("user-001", "user-001")

        assert result is True

    def test_can_manage_reservation_returns_false_for_non_owner_non_admin(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test can_manage_reservation returns False for non-owner non-admin."""
        mock_user_repo.get.return_value = regular_user

        result = auth_service.can_manage_reservation("user-001", "other-user")

        assert result is False

    def test_can_manage_reservation_returns_false_for_non_existent_user(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
    ) -> None:
        """Test can_manage_reservation returns False for non-existent user."""
        mock_user_repo.get.return_value = None

        result = auth_service.can_manage_reservation("non-existent", "user-001")

        assert result is False

    def test_can_manage_reservation_admin_can_manage_own_reservation(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test admin managing their own reservation returns True."""
        mock_user_repo.get.return_value = admin_user

        result = auth_service.can_manage_reservation("admin-001", "admin-001")

        assert result is True


class TestCanViewReservation(TestAuthorizationService):
    """Test suite for can_view_reservation method."""

    def test_can_view_reservation_returns_true_for_admin(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test can_view_reservation returns True for admin viewing any reservation."""
        mock_user_repo.get.return_value = admin_user

        result = auth_service.can_view_reservation("admin-001", "user-001")

        assert result is True

    def test_can_view_reservation_returns_true_for_owner(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test can_view_reservation returns True for reservation owner."""
        mock_user_repo.get.return_value = regular_user

        result = auth_service.can_view_reservation("user-001", "user-001")

        assert result is True

    def test_can_view_reservation_returns_false_for_non_owner_non_admin(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test can_view_reservation returns False for non-owner non-admin."""
        mock_user_repo.get.return_value = regular_user

        result = auth_service.can_view_reservation("user-001", "other-user")

        assert result is False

    def test_can_view_reservation_returns_false_for_non_existent_user(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
    ) -> None:
        """Test can_view_reservation returns False for non-existent user."""
        mock_user_repo.get.return_value = None

        result = auth_service.can_view_reservation("non-existent", "user-001")

        assert result is False

    def test_can_view_reservation_same_as_can_manage_reservation(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test can_view_reservation delegates to can_manage_reservation."""
        mock_user_repo.get.return_value = regular_user

        # Test several scenarios
        assert auth_service.can_view_reservation(
            "user-001", "user-001"
        ) == auth_service.can_manage_reservation("user-001", "user-001")
        assert auth_service.can_view_reservation(
            "user-001", "other-user"
        ) == auth_service.can_manage_reservation("user-001", "other-user")


class TestAuthorizationServiceIntegration:
    """Integration tests verifying complete authorization scenarios."""

    @pytest.fixture
    def mock_user_repo(self) -> MagicMock:
        """Create a mock UserRepository."""
        return create_autospec(UserRepository, instance=True)

    @pytest.fixture
    def auth_service(self, mock_user_repo: MagicMock) -> AuthorizationService:
        """Create an AuthorizationService with mocked repository."""
        return AuthorizationService(mock_user_repo)

    def test_full_admin_permissions(
        self, auth_service: AuthorizationService, mock_user_repo: MagicMock
    ) -> None:
        """Test that admin has all permissions."""
        admin = User(
            id="admin-001",
            name="Admin",
            email="admin@test.com",
            role=Role.ADMIN,
            is_active=True,
        )
        mock_user_repo.get.return_value = admin

        assert auth_service.is_admin("admin-001") is True
        assert auth_service.is_active_user("admin-001") is True
        assert auth_service.can_manage_rooms("admin-001") is True
        assert auth_service.can_manage_reservation("admin-001", "any-user") is True
        assert auth_service.can_view_reservation("admin-001", "any-user") is True

    def test_regular_user_limited_permissions(
        self, auth_service: AuthorizationService, mock_user_repo: MagicMock
    ) -> None:
        """Test that regular user has limited permissions."""
        user = User(
            id="user-001",
            name="Regular User",
            email="user@test.com",
            role=Role.USER,
            is_active=True,
        )
        mock_user_repo.get.return_value = user

        assert auth_service.is_admin("user-001") is False
        assert auth_service.is_active_user("user-001") is True
        assert auth_service.can_manage_rooms("user-001") is False
        assert auth_service.can_manage_reservation("user-001", "user-001") is True
        assert auth_service.can_view_reservation("user-001", "user-001") is True
        assert auth_service.can_manage_reservation("user-001", "other-user") is False
        assert auth_service.can_view_reservation("user-001", "other-user") is False

    def test_inactive_user_no_permissions(
        self, auth_service: AuthorizationService, mock_user_repo: MagicMock
    ) -> None:
        """Test that inactive user has limited permissions.

        Note: is_admin returns False for inactive user (not an admin),
        but ownership check still works - an inactive user can still
        manage their own reservations since can_manage_reservation
        allows owner access regardless of active status.
        """
        inactive = User(
            id="inactive-001",
            name="Inactive User",
            email="inactive@test.com",
            role=Role.USER,
            is_active=False,
        )
        mock_user_repo.get.return_value = inactive

        assert auth_service.is_admin("inactive-001") is False
        assert auth_service.is_active_user("inactive-001") is False
        assert auth_service.can_manage_rooms("inactive-001") is False
        # can_manage_reservation allows owner access regardless of active status
        assert (
            auth_service.can_manage_reservation("inactive-001", "inactive-001") is True
        )
        assert auth_service.can_view_reservation("inactive-001", "inactive-001") is True
        # Cannot manage/view other users' reservations
        assert (
            auth_service.can_manage_reservation("inactive-001", "other-user") is False
        )
        assert auth_service.can_view_reservation("inactive-001", "other-user") is False

    def test_inactive_admin_still_admin(
        self, auth_service: AuthorizationService, mock_user_repo: MagicMock
    ) -> None:
        """Test that inactive admin still has admin role but is not active user."""
        inactive_admin = User(
            id="inactive-admin",
            name="Inactive Admin",
            email="inactive-admin@test.com",
            role=Role.ADMIN,
            is_active=False,
        )
        mock_user_repo.get.return_value = inactive_admin

        # Admin role check returns True even for inactive admin
        assert auth_service.is_admin("inactive-admin") is True
        # But is_active_user returns False
        assert auth_service.is_active_user("inactive-admin") is False
        # can_manage_rooms depends on is_admin, so returns True
        assert auth_service.can_manage_rooms("inactive-admin") is True
        # But can_manage_reservation depends on is_admin which is True
        assert auth_service.can_manage_reservation("inactive-admin", "any-user") is True
