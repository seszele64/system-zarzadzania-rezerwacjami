"""Unit tests for authorization decorators.

This module tests the require_admin, require_auth, and require_owner_or_admin
decorator factories to verify they correctly enforce authorization requirements.
"""

from __future__ import annotations

from unittest.mock import MagicMock, create_autospec

import pytest

from models.exceptions import ForbiddenError, UnauthorizedError
from models.role import Role
from models.user import User
from repositories import UserRepository
from services.authorization_service import AuthorizationService
from services.decorators import require_admin, require_auth, require_owner_or_admin

# =============================================================================
# Shared Fixtures (defined at module level for access by all test classes)
# =============================================================================


@pytest.fixture
def mock_user_repo() -> MagicMock:
    """Create a mock UserRepository."""
    return create_autospec(UserRepository, instance=True)


@pytest.fixture
def auth_service(mock_user_repo: MagicMock) -> AuthorizationService:
    """Create an AuthorizationService with mocked repository."""
    return AuthorizationService(mock_user_repo)


@pytest.fixture
def admin_user() -> User:
    """Create a sample admin user."""
    return User(
        id="admin-001",
        name="Admin User",
        email="admin@example.com",
        role=Role.ADMIN,
        is_active=True,
    )


@pytest.fixture
def regular_user() -> User:
    """Create a sample regular user."""
    return User(
        id="user-001",
        name="Regular User",
        email="user@example.com",
        role=Role.USER,
        is_active=True,
    )


@pytest.fixture
def inactive_user() -> User:
    """Create a sample inactive user."""
    return User(
        id="inactive-001",
        name="Inactive User",
        email="inactive@example.com",
        role=Role.USER,
        is_active=False,
    )


# =============================================================================
# Test Classes
# =============================================================================


class TestRequireAdminDecorator:
    """Test suite for require_admin decorator."""

    def test_allows_admin_user(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that admin user can execute decorated method."""
        mock_user_repo.get.return_value = admin_user

        @require_admin(auth_service)
        def mock_method(self: object, current_user_id: str, room_id: str) -> str:
            return f"success: {room_id}"

        result = mock_method(None, "admin-001", "room-001")

        assert result == "success: room-001"

    def test_blocks_non_admin_user(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test that non-admin user gets ForbiddenError."""
        mock_user_repo.get.return_value = regular_user

        @require_admin(auth_service)
        def mock_method(self: object, current_user_id: str, room_id: str) -> str:
            return f"success: {room_id}"

        with pytest.raises(ForbiddenError) as exc_info:
            mock_method(None, "user-001", "room-001")

        assert "Admin role required" in str(exc_info.value)
        assert "user-001" in str(exc_info.value)

    def test_blocks_non_existent_user(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
    ) -> None:
        """Test that non-existent user gets ForbiddenError."""
        mock_user_repo.get.return_value = None

        @require_admin(auth_service)
        def mock_method(self: object, current_user_id: str, room_id: str) -> str:
            return f"success: {room_id}"

        with pytest.raises(ForbiddenError) as exc_info:
            mock_method(None, "non-existent", "room-001")

        assert "Admin role required" in str(exc_info.value)
        assert "non-existent" in str(exc_info.value)

    def test_raises_unauthorized_without_current_user_id(
        self,
        auth_service: AuthorizationService,
    ) -> None:
        """Test that missing current_user_id raises UnauthorizedError."""
        mock_user_repo = create_autospec(UserRepository, instance=True)
        mock_user_repo.get.return_value = None

        @require_admin(auth_service)
        def mock_method(self: object, current_user_id: str, room_id: str) -> str:
            return "success"

        with pytest.raises(UnauthorizedError) as exc_info:
            # Call without providing current_user_id as positional arg
            mock_method(None)  # type: ignore

        assert "current_user_id is required" in str(exc_info.value)

    def test_admin_user_with_inactive_status(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
    ) -> None:
        """Test that inactive admin can still use admin decorator.

        Note: is_admin checks role, not active status. An admin who is
        inactive still has admin privileges (role-based check).
        """
        inactive_admin = User(
            id="inactive-admin",
            name="Inactive Admin",
            email="inactive-admin@example.com",
            role=Role.ADMIN,
            is_active=False,
        )
        mock_user_repo.get.return_value = inactive_admin

        @require_admin(auth_service)
        def mock_method(self: object, current_user_id: str, room_id: str) -> str:
            return f"success: {room_id}"

        # Inactive admin should still be allowed through require_admin
        result = mock_method(None, "inactive-admin", "room-001")
        assert result == "success: room-001"


class TestRequireAuthDecorator:
    """Test suite for require_auth decorator."""

    def test_allows_authenticated_active_user(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test that authenticated active user can execute decorated method."""
        mock_user_repo.get.return_value = regular_user

        @require_auth(auth_service)
        def mock_method(self: object, current_user_id: str, room_id: str) -> str:
            return f"success: {room_id}"

        result = mock_method(None, "user-001", "room-001")

        assert result == "success: room-001"

    def test_blocks_inactive_user(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        inactive_user: User,
    ) -> None:
        """Test that inactive user gets UnauthorizedError."""
        mock_user_repo.get.return_value = inactive_user

        @require_auth(auth_service)
        def mock_method(self: object, current_user_id: str, room_id: str) -> str:
            return f"success: {room_id}"

        with pytest.raises(UnauthorizedError) as exc_info:
            mock_method(None, "inactive-001", "room-001")

        assert "not authenticated or is inactive" in str(exc_info.value)
        assert "inactive-001" in str(exc_info.value)

    def test_blocks_non_existent_user(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
    ) -> None:
        """Test that non-existent user gets UnauthorizedError."""
        mock_user_repo.get.return_value = None

        @require_auth(auth_service)
        def mock_method(self: object, current_user_id: str, room_id: str) -> str:
            return f"success: {room_id}"

        with pytest.raises(UnauthorizedError) as exc_info:
            mock_method(None, "non-existent", "room-001")

        assert "not authenticated or is inactive" in str(exc_info.value)
        assert "non-existent" in str(exc_info.value)

    def test_raises_unauthorized_without_current_user_id(
        self,
        auth_service: AuthorizationService,
    ) -> None:
        """Test that missing current_user_id raises UnauthorizedError."""

        @require_auth(auth_service)
        def mock_method(self: object, current_user_id: str, room_id: str) -> str:
            return "success"

        with pytest.raises(UnauthorizedError) as exc_info:
            mock_method(None)  # type: ignore

        assert "current_user_id is required" in str(exc_info.value)

    def test_allows_admin_who_is_active(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that active admin can execute decorated method."""
        mock_user_repo.get.return_value = admin_user

        @require_auth(auth_service)
        def mock_method(self: object, current_user_id: str, room_id: str) -> str:
            return f"success: {room_id}"

        result = mock_method(None, "admin-001", "room-001")

        assert result == "success: room-001"


class TestRequireOwnerOrAdminDecorator:
    """Test suite for require_owner_or_admin decorator."""

    def test_allows_resource_owner(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test that resource owner can execute decorated method."""
        mock_user_repo.get.return_value = regular_user

        # Create a mock reservation object
        class MockReservation:
            user_id = "user-001"

        @require_owner_or_admin(auth_service, lambda res: res.user_id)
        def mock_method(
            self: object, current_user_id: str, reservation: MockReservation
        ) -> str:
            return f"success: {reservation}"

        result = mock_method(None, "user-001", MockReservation())

        # The result contains the object representation, not "MockReservation()"
        assert "MockReservation" in result

    def test_allows_admin_user(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that admin user can execute decorated method for any resource."""
        mock_user_repo.get.return_value = admin_user

        class MockReservation:
            user_id = "user-001"  # owned by different user

        @require_owner_or_admin(auth_service, lambda res: res.user_id)
        def mock_method(
            self: object, current_user_id: str, reservation: MockReservation
        ) -> str:
            return f"success: {reservation}"

        result = mock_method(None, "admin-001", MockReservation())

        # The result contains the object representation, not "MockReservation()"
        assert "MockReservation" in result

    def test_blocks_non_owner_non_admin(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test that non-owner non-admin gets ForbiddenError."""
        mock_user_repo.get.return_value = regular_user

        class MockReservation:
            user_id = "other-user-001"  # owned by different user

        @require_owner_or_admin(auth_service, lambda res: res.user_id)
        def mock_method(
            self: object, current_user_id: str, reservation: MockReservation
        ) -> str:
            return f"success: {reservation}"

        with pytest.raises(ForbiddenError) as exc_info:
            mock_method(None, "user-001", MockReservation())

        assert "not authorized to manage this resource" in str(exc_info.value)
        assert "user-001" in str(exc_info.value)

    def test_blocks_when_resource_user_id_is_none(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test that non-owner gets ForbiddenError when resource has no user_id."""
        mock_user_repo.get.return_value = regular_user

        class MockReservation:
            user_id = None  # no owner

        @require_owner_or_admin(auth_service, lambda res: res.user_id)
        def mock_method(
            self: object, current_user_id: str, reservation: MockReservation
        ) -> str:
            return f"success: {reservation}"

        with pytest.raises(ForbiddenError) as exc_info:
            mock_method(None, "user-001", MockReservation())

        assert "not authorized to manage this resource" in str(exc_info.value)

    def test_raises_unauthorized_without_current_user_id(
        self,
        auth_service: AuthorizationService,
    ) -> None:
        """Test that missing current_user_id raises UnauthorizedError."""

        @require_owner_or_admin(auth_service, lambda res: res.user_id)
        def mock_method(self: object, current_user_id: str, reservation: object) -> str:
            return "success"

        with pytest.raises(UnauthorizedError) as exc_info:
            mock_method(None)  # type: ignore

        assert "current_user_id is required" in str(exc_info.value)

    def test_uses_resource_from_positional_arg(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test that resource is extracted from positional argument (args[2])."""
        mock_user_repo.get.return_value = regular_user

        class MockReservation:
            def __init__(self, owner_id: str) -> None:
                self.user_id = owner_id

        @require_owner_or_admin(auth_service, lambda res: res.user_id)
        def mock_method(
            self: object,
            current_user_id: str,
            reservation: MockReservation,
        ) -> str:
            return f"owner: {reservation.user_id}"

        # Owner calling - should succeed
        result = mock_method(None, "user-001", MockReservation("user-001"))
        assert result == "owner: user-001"

        # Non-owner calling - should fail
        with pytest.raises(ForbiddenError):
            mock_method(None, "user-001", MockReservation("other-user"))


class TestDecoratorPreservesFunctionMetadata:
    """Test that decorators preserve function metadata."""

    def test_require_admin_preserves_function_name(
        self, auth_service: AuthorizationService
    ) -> None:
        """Test that require_admin preserves the wrapped function's name."""

        @require_admin(auth_service)
        def my_function(self: object, current_user_id: str) -> str:
            return "test"

        assert my_function.__name__ == "my_function"

    def test_require_auth_preserves_function_name(
        self, auth_service: AuthorizationService
    ) -> None:
        """Test that require_auth preserves the wrapped function's name."""

        @require_auth(auth_service)
        def my_function(self: object, current_user_id: str) -> str:
            return "test"

        assert my_function.__name__ == "my_function"

    def test_require_owner_or_admin_preserves_function_name(
        self, auth_service: AuthorizationService
    ) -> None:
        """Test that require_owner_or_admin preserves the wrapped function's name."""

        @require_owner_or_admin(auth_service, lambda res: None)
        def my_function(self: object, current_user_id: str) -> str:
            return "test"

        assert my_function.__name__ == "my_function"

    def test_require_admin_preserves_docstring(
        self, auth_service: AuthorizationService
    ) -> None:
        """Test that require_admin preserves the wrapped function's docstring."""

        @require_admin(auth_service)
        def my_function(self: object, current_user_id: str) -> str:
            """This is my docstring."""
            return "test"

        assert my_function.__doc__ == "This is my docstring."


class TestDecoratorWithKeywordArguments:
    """Test decorators with keyword argument scenarios."""

    def test_require_admin_with_kwargs(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test require_admin works with keyword arguments."""
        mock_user_repo.get.return_value = admin_user

        @require_admin(auth_service)
        def mock_method(
            self: object,
            current_user_id: str,
            room_id: str,
            force: bool = False,
        ) -> str:
            return f"room: {room_id}, force: {force}"

        # Call with mixed positional and keyword arguments
        result = mock_method(None, "admin-001", room_id="room-001", force=True)
        assert result == "room: room-001, force: True"

    def test_require_auth_with_kwargs(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test require_auth works with keyword arguments."""
        mock_user_repo.get.return_value = regular_user

        @require_auth(auth_service)
        def mock_method(
            self: object,
            current_user_id: str,
            room_id: str,
            force: bool = False,
        ) -> str:
            return f"room: {room_id}, force: {force}"

        result = mock_method(None, "user-001", room_id="room-001")
        assert result == "room: room-001, force: False"

    def test_require_owner_or_admin_with_kwargs(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        regular_user: User,
    ) -> None:
        """Test require_owner_or_admin works with keyword arguments for other params."""
        mock_user_repo.get.return_value = regular_user

        class MockReservation:
            def __init__(self, owner_id: str) -> None:
                self.user_id = owner_id

        @require_owner_or_admin(auth_service, lambda res: res.user_id)
        def mock_method(
            self: object,
            current_user_id: str,
            reservation: MockReservation,
            reason: str = "",
        ) -> str:
            return f"cancelled: {reservation.user_id}, reason: {reason}"

        result = mock_method(
            None,
            "user-001",
            reservation=MockReservation("user-001"),
            reason="no longer needed",
        )
        assert result == "cancelled: user-001, reason: no longer needed"


class TestDecoratorIntegrationScenarios:
    """Integration tests for decorator scenarios."""

    def test_decorator_stacking(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
        admin_user: User,
    ) -> None:
        """Test that decorators can be stacked (though unusual in practice)."""
        mock_user_repo.get.return_value = admin_user

        @require_auth(auth_service)
        @require_admin(auth_service)
        def mock_method(self: object, current_user_id: str, room_id: str) -> str:
            return f"success: {room_id}"

        result = mock_method(None, "admin-001", "room-001")
        assert result == "success: room-001"

    def test_require_admin_with_non_admin_regular_user_with_same_id(
        self,
        auth_service: AuthorizationService,
        mock_user_repo: MagicMock,
    ) -> None:
        """Test require_admin for admin user with ID similar to regular user."""
        # Create a regular user with different ID
        regular_user = User(
            id="admin-002",
            name="Admin Two",
            email="admin2@example.com",
            role=Role.ADMIN,  # This one IS admin
            is_active=True,
        )
        mock_user_repo.get.return_value = regular_user

        @require_admin(auth_service)
        def mock_method(self: object, current_user_id: str, room_id: str) -> str:
            return f"success: {room_id}"

        # admin-002 is admin, should be allowed
        result = mock_method(None, "admin-002", "room-001")
        assert result == "success: room-001"
