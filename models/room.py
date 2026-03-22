"""Room model for the Room Reservation Management System."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING

from pydantic import field_validator
from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel

from models.audit import AuditFields

if TYPE_CHECKING:
    pass


class RoomStatus(str, Enum):
    """Room availability status.

    Attributes:
        ACTIVE: Room is available for booking.
        INACTIVE: Room is not available for booking.
        MAINTENANCE: Room is under maintenance.
    """

    ACTIVE = "active"
    INACTIVE = "inactive"
    MAINTENANCE = "maintenance"


class Room(SQLModel, AuditFields, table=True):
    """Domain model for a meeting room.

    This model represents a meeting room that can be reserved by users.
    It includes validation constraints and tracks room status.

    Attributes:
        id: Unique room identifier (primary key).
        name: Human-readable room name (1-100 characters).
        capacity: Maximum number of people the room can accommodate (>0).
        location: Physical location of the room (e.g., "Floor 1, Building A").
        amenities: List of available amenities (projector, whiteboard, etc.).
        status: Current availability status of the room.
        version: Optimistic locking version number.
        created_at: Timestamp when the room was created.
        updated_at: Timestamp when the room was last updated.

    Example:
        >>> room = Room(
        ...     id="room-001",
        ...     name="Conference Room A",
        ...     capacity=10,
        ...     location="Floor 1",
        ...     amenities=["projector", "whiteboard"],
        ... )
        >>> print(room.name)
        Conference Room A
    """

    id: str = Field(primary_key=True, description="Unique room identifier")
    name: str = Field(
        min_length=1,
        max_length=100,
        description="Human-readable room name (1-100 characters)",
    )
    capacity: int = Field(gt=0, description="Maximum room capacity (>0)")
    location: str = Field(description="Physical location of the room")
    amenities: list[str] = Field(
        default_factory=list,
        sa_column=Column(JSON),
        description="List of available amenities",
    )
    status: RoomStatus = Field(
        default=RoomStatus.ACTIVE,
        description="Current availability status",
    )
    version: int = Field(
        default=1,
        description="Optimistic locking version number",
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp when the room was created",
    )
    updated_at: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp when the room was last updated",
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate and trim room name.

        Args:
            v: The name string to validate.

        Returns:
            The validated and trimmed name string.
        """
        return v.strip()

    class Config:
        """SQLModel configuration."""

        # Enable Pydantic v2 validation
        validate_assignment = True

    def is_available(self) -> bool:
        """Check if the room is available for booking.

        Returns:
            True if room status is ACTIVE, False otherwise.
        """
        return self.status == RoomStatus.ACTIVE
