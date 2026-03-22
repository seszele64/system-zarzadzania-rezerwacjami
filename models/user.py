"""User model for the Room Reservation Management System."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import EmailStr, field_validator
from sqlmodel import Field, SQLModel

from models.role import Role

if TYPE_CHECKING:
    pass


class User(SQLModel, table=True):
    """Domain model for a system user.

    This model represents a user in the reservation system.

    Attributes:
        id: Unique user identifier (primary key).
        name: User's full name.
        email: User's email address.
        role: User's role (Admin or User).
        is_active: Whether the user account is active.

    Example:
        >>> user = User(
        ...     id="user-001",
        ...     name="John Doe",
        ...     email="john.doe@example.com",
        ...     role=Role.USER,
        ... )
        >>> print(user.name)
        John Doe

    Raises:
        ValueError: If name is empty or email is invalid.
    """

    id: str = Field(primary_key=True, description="Unique user identifier")
    name: str = Field(min_length=1, description="User's full name")
    email: EmailStr = Field(description="User's email address")
    role: Role = Field(default=Role.USER, description="User's role")
    is_active: bool = Field(
        default=True, description="Whether the user account is active"
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate that name is not empty after stripping whitespace.

        Args:
            v: The name string to validate.

        Returns:
            The validated and trimmed name string.

        Raises:
            ValueError: If name is empty after stripping whitespace.
        """
        if not v or not str(v).strip():
            raise ValueError("Name cannot be empty")
        return str(v).strip()

    class Config:
        """SQLModel configuration."""

        validate_assignment = True
