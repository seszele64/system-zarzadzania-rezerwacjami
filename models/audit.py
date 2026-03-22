"""Audit fields mixin for tracking user who created/updated records."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import field_validator
from sqlmodel import Field

if TYPE_CHECKING:
    pass


class AuditFields:
    """Mixin class providing audit trail fields for created_by and updated_by.

    This mixin adds fields to track which user created and last updated
    a record. It provides validation to ensure user IDs are meaningful
    and convenience methods for setting the fields.

    Attributes:
        created_by: User ID of the person who created the record (None if unknown).
        updated_by: User ID of the person who last updated the record (None if unknown).

    Example:
        >>> class Room(AuditFields, SQLModel, table=True):
        ...     id: str = Field(primary_key=True)
        ...     name: str
        ...
        >>> room = Room(name="Conference Room")
        >>> room.set_created_by("user-123")
        >>> print(room.created_by)
        user-123
    """

    created_by: str | None = Field(
        default=None,
        max_length=100,
        description="User ID of the person who created the record",
    )
    updated_by: str | None = Field(
        default=None,
        max_length=100,
        description="User ID of the person who last updated the record",
    )

    @field_validator("created_by", "updated_by")
    @classmethod
    def validate_user_id(cls, v: str | None) -> str | None:
        """Validate that user IDs are not empty or whitespace-only.

        Args:
            v: The user ID string to validate.

        Returns:
            The validated user ID string or None.

        Raises:
            ValueError: If the user ID is an empty string or whitespace-only.
        """
        if v is not None:
            v = v.strip()
            if v == "":
                raise ValueError("User ID cannot be empty")
        return v

    def set_created_by(self, user_id: str) -> None:
        """Set the created_by field to the specified user ID.

        Args:
            user_id: The user ID to set as the creator.
        """
        self.created_by = user_id.strip()

    def set_updated_by(self, user_id: str) -> None:
        """Set the updated_by field to the specified user ID.

        Args:
            user_id: The user ID to set as the last updater.
        """
        self.updated_by = user_id.strip()
