"""Pydantic DTO schemas for safe data transfer outside SQLAlchemy sessions.

This module provides Data Transfer Objects (DTOs) that are used to transfer
data between the database layer and the UI layer. Using DTOs instead of
ORM entities prevents DetachedInstanceError when accessing ORM objects
outside of a database session context.

The DTOs are simple data containers that can be safely serialized and used
by Streamlit pages without maintaining a database session connection.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from infrastructure.pagination import PaginatedResult


class RoomDTO(BaseModel):
    """Data Transfer Object for Room entity.

    This DTO contains all fields from the Room ORM model and is used
    to transfer room data to UI components without maintaining a
    database session.

    Attributes:
        id: Unique room identifier.
        name: Human-readable room name.
        capacity: Maximum number of people the room can accommodate.
        location: Physical location of the room.
        amenities: List of available amenities.
        status: Current availability status as string (e.g., "active").
        version: Optimistic locking version number.
        created_at: Timestamp when the room was created.
        updated_at: Timestamp when the room was last updated.
        created_by: User ID who created the room (None if unknown).
        updated_by: User ID who last updated the room (None if unknown).

    Example:
        >>> dto = RoomDTO(
        ...     id="room-001",
        ...     name="Conference Room A",
        ...     capacity=10,
        ...     location="Floor 1",
        ...     amenities=["projector", "whiteboard"],
        ...     status="active",
        ...     version=1,
        ...     created_at=datetime.now(),
        ...     updated_at=datetime.now(),
        ... )
        >>> print(dto.name)
        Conference Room A
    """

    id: str = Field(description="Unique room identifier")
    name: str = Field(description="Human-readable room name")
    capacity: int = Field(gt=0, description="Maximum room capacity")
    location: str = Field(description="Physical location of the room")
    amenities: list[str] = Field(
        default_factory=list,
        description="List of available amenities",
    )
    status: str = Field(description="Current availability status as string")
    version: int = Field(description="Optimistic locking version number")
    created_at: datetime = Field(description="Timestamp when the room was created")
    updated_at: datetime = Field(description="Timestamp when the room was last updated")
    created_by: str | None = Field(
        default=None,
        description="User ID who created the room",
    )
    updated_by: str | None = Field(
        default=None,
        description="User ID who last updated the room",
    )

    @classmethod
    def from_orm(cls, obj: Any) -> RoomDTO:
        """Create a RoomDTO instance from an ORM Room entity.

        Args:
            obj: The ORM Room object to convert.

        Returns:
            A RoomDTO instance with all fields populated from the ORM object.
        """
        return cls(
            id=obj.id,
            name=obj.name,
            capacity=obj.capacity,
            location=obj.location,
            amenities=obj.amenities if obj.amenities is not None else [],
            status=obj.status.value
            if hasattr(obj.status, "value")
            else str(obj.status),
            version=obj.version,
            created_at=obj.created_at,
            updated_at=obj.updated_at,
            created_by=obj.created_by,
            updated_by=obj.updated_by,
        )

    class Config:
        """Pydantic configuration."""

        str_strip_whitespace = True


class ReservationDTO(BaseModel):
    """Data Transfer Object for Reservation entity.

    This DTO contains all fields from the Reservation ORM model and is used
    to transfer reservation data to UI components without maintaining a
    database session.

    Attributes:
        id: Unique reservation identifier.
        room_id: Foreign key referencing the reserved room.
        user_id: Identifier of the user who made the reservation.
        title: Title or purpose of the reservation.
        start_time: When the reservation begins.
        end_time: When the reservation ends.
        status: Current status (e.g., "confirmed", "cancelled").
        version: Optimistic locking version number.
        created_at: Timestamp when the reservation was created.
        updated_at: Timestamp when the reservation was last updated.
        created_by: User ID who created the reservation (None if unknown).
        updated_by: User ID who last updated the reservation (None if unknown).

    Example:
        >>> dto = ReservationDTO(
        ...     id="res-001",
        ...     room_id="room-001",
        ...     user_id="user-001",
        ...     title="Team Meeting",
        ...     start_time=datetime(2024, 1, 15, 9, 0),
        ...     end_time=datetime(2024, 1, 15, 10, 0),
        ...     status="confirmed",
        ...     version=1,
        ...     created_at=datetime.now(),
        ...     updated_at=datetime.now(),
        ... )
        >>> print(dto.title)
        Team Meeting
    """

    id: str = Field(description="Unique reservation identifier")
    room_id: str = Field(description="Foreign key referencing the reserved room")
    user_id: str = Field(description="Identifier of the user who made the reservation")
    title: str = Field(description="Title or purpose of the reservation")
    start_time: datetime = Field(description="When the reservation begins")
    end_time: datetime = Field(description="When the reservation ends")
    status: str = Field(description="Current status (confirmed or cancelled)")
    version: int = Field(description="Optimistic locking version number")
    created_at: datetime = Field(
        description="Timestamp when the reservation was created"
    )
    updated_at: datetime = Field(
        description="Timestamp when the reservation was last updated"
    )
    created_by: str | None = Field(
        default=None,
        description="User ID who created the reservation",
    )
    updated_by: str | None = Field(
        default=None,
        description="User ID who last updated the reservation",
    )

    @classmethod
    def from_orm(cls, obj: Any) -> ReservationDTO:
        """Create a ReservationDTO instance from an ORM Reservation entity.

        Args:
            obj: The ORM Reservation object to convert.

        Returns:
            A ReservationDTO instance with all fields populated from the ORM object.
        """
        return cls(
            id=obj.id,
            room_id=obj.room_id,
            user_id=obj.user_id,
            title=obj.title,
            start_time=obj.start_time,
            end_time=obj.end_time,
            status=obj.status,
            version=obj.version if hasattr(obj, "version") else 1,
            created_at=obj.created_at,
            updated_at=obj.updated_at,
            created_by=obj.created_by,
            updated_by=obj.updated_by,
        )

    class Config:
        """Pydantic configuration."""

        str_strip_whitespace = True


class PaginatedResultRoomDTO(PaginatedResult[RoomDTO]):
    """Paginated result container for RoomDTO items.

    This class extends PaginatedResult with RoomDTO as the generic type,
    providing type-safe pagination for room query results.

    Attributes:
        items: List of RoomDTO items for the current page.
        total: Total count of rooms across all pages.
        page: Current page number (1-indexed).
        page_size: Number of items per page.

    Example:
        >>> result = PaginatedResultRoomDTO(
        ...     items=[RoomDTO(...) for _ in range(10)],
        ...     total=50,
        ...     page=1,
        ...     page_size=10,
        ... )
        >>> print(result.total_pages)
        5
    """

    pass


class PaginatedResultReservationDTO(PaginatedResult[ReservationDTO]):
    """Paginated result container for ReservationDTO items.

    This class extends PaginatedResult with ReservationDTO as the generic type,
    providing type-safe pagination for reservation query results.

    Attributes:
        items: List of ReservationDTO items for the current page.
        total: Total count of reservations across all pages.
        page: Current page number (1-indexed).
        page_size: Number of items per page.

    Example:
        >>> result = PaginatedResultReservationDTO(
        ...     items=[ReservationDTO(...) for _ in range(10)],
        ...     total=100,
        ...     page=2,
        ...     page_size=10,
        ... )
        >>> print(result.total_pages)
        10
    """

    pass
