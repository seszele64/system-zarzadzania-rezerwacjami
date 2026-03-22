"""Tests for exception classes."""

import pytest

from models.exceptions import (
    AuthorizationError,
    ForbiddenError,
    ReservationError,
    UnauthorizedError,
)


class TestAuthorizationError:
    """Test suite for AuthorizationError exception."""

    def test_authorization_error_is_reservation_error_subclass(self) -> None:
        """Test that AuthorizationError is a subclass of ReservationError."""
        assert issubclass(AuthorizationError, ReservationError)

    def test_authorization_error_instantiation(self) -> None:
        """Test that AuthorizationError can be instantiated."""
        exc = AuthorizationError()
        assert exc is not None

    def test_authorization_error_with_message(self) -> None:
        """Test that AuthorizationError can be instantiated with a message."""
        message = "User lacks permission"
        exc = AuthorizationError(message)
        assert str(exc) == message

    def test_authorization_error_can_be_caught_as_reservation_error(self) -> None:
        """Test that AuthorizationError can be caught with except ReservationError."""
        with pytest.raises(ReservationError):
            raise AuthorizationError("Test message")

    def test_authorization_error_can_be_caught_directly(self) -> None:
        """Test that AuthorizationError can be caught with except AuthorizationError."""
        with pytest.raises(AuthorizationError):
            raise AuthorizationError("Test message")


class TestUnauthorizedError:
    """Test suite for UnauthorizedError exception."""

    def test_unauthorized_error_is_authorization_error_subclass(self) -> None:
        """Test that UnauthorizedError is a subclass of AuthorizationError."""
        assert issubclass(UnauthorizedError, AuthorizationError)

    def test_unauthorized_error_instantiation(self) -> None:
        """Test that UnauthorizedError can be instantiated."""
        exc = UnauthorizedError()
        assert exc is not None

    def test_unauthorized_error_with_message(self) -> None:
        """Test that UnauthorizedError can be instantiated with a message."""
        message = "Authentication required"
        exc = UnauthorizedError(message)
        assert str(exc) == message

    def test_unauthorized_error_can_be_caught_as_authorization_error(self) -> None:
        """Test that UnauthorizedError can be caught with except AuthorizationError."""
        with pytest.raises(AuthorizationError):
            raise UnauthorizedError("Test message")

    def test_unauthorized_error_can_be_caught_directly(self) -> None:
        """Test that UnauthorizedError can be caught with except UnauthorizedError."""
        with pytest.raises(UnauthorizedError):
            raise UnauthorizedError("Test message")

    def test_unauthorized_error_includes_authentication_message(self) -> None:
        """Test that UnauthorizedError message indicates authentication is required."""
        message = "Authentication is required to access this resource"
        exc = UnauthorizedError(message)
        assert "authentication" in str(exc).lower()


class TestForbiddenError:
    """Test suite for ForbiddenError exception."""

    def test_forbidden_error_is_authorization_error_subclass(self) -> None:
        """Test that ForbiddenError is a subclass of AuthorizationError."""
        assert issubclass(ForbiddenError, AuthorizationError)

    def test_forbidden_error_instantiation(self) -> None:
        """Test that ForbiddenError can be instantiated."""
        exc = ForbiddenError()
        assert exc is not None

    def test_forbidden_error_with_message(self) -> None:
        """Test that ForbiddenError can be instantiated with a message."""
        message = "Access denied"
        exc = ForbiddenError(message)
        assert str(exc) == message

    def test_forbidden_error_can_be_caught_as_authorization_error(self) -> None:
        """Test that ForbiddenError can be caught with except AuthorizationError."""
        with pytest.raises(AuthorizationError):
            raise ForbiddenError("Test message")

    def test_forbidden_error_can_be_caught_directly(self) -> None:
        """Test that ForbiddenError can be caught with except ForbiddenError."""
        with pytest.raises(ForbiddenError):
            raise ForbiddenError("Test message")

    def test_forbidden_error_includes_permission_message(self) -> None:
        """Test that ForbiddenError message indicates lack of permissions."""
        message = "User does not have required permissions"
        exc = ForbiddenError(message)
        assert "permission" in str(exc).lower()


class TestExceptionHierarchy:
    """Test suite for exception class hierarchy."""

    def test_unauthorized_error_also_caught_by_reservation_error(self) -> None:
        """Test that UnauthorizedError can also be caught as ReservationError."""
        with pytest.raises(ReservationError):
            raise UnauthorizedError("Test message")

    def test_forbidden_error_also_caught_by_reservation_error(self) -> None:
        """Test that ForbiddenError can also be caught as ReservationError."""
        with pytest.raises(ReservationError):
            raise ForbiddenError("Test message")

    def test_exception_chaining_with_authorization_error(self) -> None:
        """Test that authorization exceptions support exception chaining."""
        original_exc = ValueError("Original error")
        auth_exc = AuthorizationError("Auth error")
        auth_exc.__cause__ = original_exc
        assert auth_exc.__cause__ is original_exc

    def test_custom_message_overrides_default(self) -> None:
        """Test that custom message overrides any default message."""
        custom_msg = "Custom authorization error message"
        exc = AuthorizationError(custom_msg)
        assert str(exc) == custom_msg
        assert "Custom authorization error message" in str(exc)
