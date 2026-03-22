"""Tests for User model."""

import pytest
from pydantic import ValidationError

from models.role import Role
from models.user import User


class TestRole:
    """Test suite for Role enum."""

    def test_admin_value(self) -> None:
        """Test Role.ADMIN equals 'admin'."""
        assert Role.ADMIN == "admin"

    def test_user_value(self) -> None:
        """Test Role.USER equals 'user'."""
        assert Role.USER == "user"


class TestUser:
    """Test suite for User model."""

    def test_user_has_id_field(self) -> None:
        """Test User has id field."""
        user = User(
            id="user-001",
            name="John Doe",
            email="john@example.com",
            role=Role.USER,
        )
        assert user.id == "user-001"

    def test_user_has_name_field(self) -> None:
        """Test User has name field."""
        user = User(
            id="user-001",
            name="John Doe",
            email="john@example.com",
            role=Role.USER,
        )
        assert user.name == "John Doe"

    def test_user_has_email_field(self) -> None:
        """Test User has email field."""
        user = User(
            id="user-001",
            name="John Doe",
            email="john@example.com",
            role=Role.USER,
        )
        assert user.email == "john@example.com"

    def test_user_has_role_field(self) -> None:
        """Test User has role field with Role type."""
        user = User(
            id="user-001",
            name="John Doe",
            email="john@example.com",
            role=Role.ADMIN,
        )
        assert user.role == Role.ADMIN
        assert isinstance(user.role, Role)

    def test_user_is_active_defaults_to_true(self) -> None:
        """Test is_active defaults to True when not specified."""
        user = User(
            id="user-001",
            name="John Doe",
            email="john@example.com",
            role=Role.USER,
        )
        assert user.is_active is True

    def test_user_name_cannot_be_empty(self) -> None:
        """Test that empty name raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            User(
                id="user-001",
                name="",
                email="john@example.com",
                role=Role.USER,
            )
        assert "name" in str(exc_info.value).lower()

    def test_user_name_cannot_be_whitespace_only(self) -> None:
        """Test that whitespace-only name raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            User(
                id="user-001",
                name="   ",
                email="john@example.com",
                role=Role.USER,
            )
        assert "name" in str(exc_info.value).lower()

    def test_user_email_must_be_valid_format(self) -> None:
        """Test that invalid email format raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            User(
                id="user-001",
                name="John Doe",
                email="invalid-email",
                role=Role.USER,
            )
        assert "email" in str(exc_info.value).lower()

    def test_user_email_without_at_symbol(self) -> None:
        """Test that email without @ symbol raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            User(
                id="user-001",
                name="John Doe",
                email="johndoeexample.com",
                role=Role.USER,
            )
        assert "email" in str(exc_info.value).lower()

    def test_user_with_admin_role(self) -> None:
        """Test creating user with Admin role."""
        user = User(
            id="admin-001",
            name="Admin User",
            email="admin@example.com",
            role=Role.ADMIN,
        )
        assert user.role == Role.ADMIN
        assert user.is_active is True

    def test_user_with_user_role(self) -> None:
        """Test creating user with User role."""
        user = User(
            id="user-001",
            name="Regular User",
            email="user@example.com",
            role=Role.USER,
        )
        assert user.role == Role.USER
        assert user.is_active is True

    def test_user_can_set_is_active_to_false(self) -> None:
        """Test that is_active can be explicitly set to False."""
        user = User(
            id="user-001",
            name="John Doe",
            email="john@example.com",
            role=Role.USER,
            is_active=False,
        )
        assert user.is_active is False

    def test_user_name_trimming(self) -> None:
        """Test that user name whitespace is trimmed."""
        user = User(
            id="user-001",
            name="  John Doe  ",
            email="john@example.com",
            role=Role.USER,
        )
        assert user.name == "John Doe"

    def test_user_with_valid_email_formats(self) -> None:
        """Test various valid email formats."""
        valid_emails = [
            "user@example.com",
            "user.name@example.com",
            "user+tag@example.com",
            "user@subdomain.example.com",
        ]
        for email in valid_emails:
            user = User(
                id="user-001",
                name="Test User",
                email=email,
                role=Role.USER,
            )
            assert user.email == email

    def test_user_role_defaults_to_user(self) -> None:
        """Test that role defaults to USER when not specified."""
        user = User(
            id="user-001",
            name="John Doe",
            email="john@example.com",
        )
        assert user.role == Role.USER
