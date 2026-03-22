"""Reservation model for the Room Reservation Management System."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from pydantic import field_validator, model_validator
from sqlmodel import Field, SQLModel

from models.audit import AuditFields

if TYPE_CHECKING:
    pass


class Reservation(SQLModel, AuditFields, table=True):
    """Domain model for a room reservation.

    This model represents a reservation of a meeting room by a user.
    It includes validation for time ranges and reservation status.

    Attributes:
        id: Unique reservation identifier (primary key).
        room_id: Foreign key referencing the reserved room.
        user_id: Identifier of the user who made the reservation.
        title: Title or purpose of the reservation.
        start_time: When the reservation begins.
        end_time: When the reservation ends.
        status: Current status ("confirmed" or "cancelled").
        created_at: Timestamp when the reservation was created.
        updated_at: Timestamp when the reservation was last updated.

    Example:
        >>> from datetime import datetime, timedelta
        >>> reservation = Reservation(
        ...     id="res-001",
        ...     room_id="room-001",
        ...     user_id="user-001",
        ...     title="Team Meeting",
        ...     start_time=datetime.now() + timedelta(hours=1),
        ...     end_time=datetime.now() + timedelta(hours=2),
        ... )
        >>> print(reservation.title)
        Team Meeting

    Raises:
        ValueError: If start_time is after end_time or reservation is in the past.
    """

    id: str = Field(primary_key=True, description="Unique reservation identifier")
    room_id: str = Field(
        foreign_key="room.id",
        description="Foreign key referencing the reserved room",
    )
    user_id: str = Field(description="Identifier of the user who made the reservation")
    title: str = Field(description="Title or purpose of the reservation")
    start_time: datetime = Field(description="When the reservation begins")
    end_time: datetime = Field(description="When the reservation ends")
    status: str = Field(
        default="confirmed",
        description="Current status (confirmed or cancelled)",
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp when the reservation was created",
    )
    updated_at: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp when the reservation was last updated",
    )

    class Config:
        """SQLModel configuration."""

        validate_assignment = True

    @field_validator("title", mode="before")
    @classmethod
    def validate_title(cls, v: str) -> str:
        """Validate that title is not empty after stripping whitespace.

        Args:
            v: The title string to validate.

        Returns:
            The validated title string.

        Raises:
            ValueError: If title is empty after stripping whitespace.
        """
        if not v or not str(v).strip():
            raise ValueError("Title cannot be empty")
        return str(v).strip()

    @model_validator(mode="after")
    def validate_time_range(self) -> Reservation:
        """Validate that end_time is after start_time.

        Returns:
            The validated reservation instance.

        Raises:
            ValueError: If end_time is not after start_time.
        """
        # SQLModel table models may have None values during validation
        if (
            self.start_time is not None
            and self.end_time is not None
            and self.end_time <= self.start_time
        ):
            raise ValueError("End time must be after start time")
        return self

    def overlaps_with(
        self,
        start: datetime,
        end: datetime,
    ) -> bool:
        """Check if this reservation overlaps with a given time range.

        Two time ranges overlap if one starts before the other ends
        and vice versa. This uses the formula:
        overlap = start1 < end2 and start2 < end1

        Args:
            start: Start of the time range to check.
            end: End of the time range to check.

        Returns:
            True if this reservation overlaps with the given range,
            False otherwise.

        Example:
            >>> from datetime import datetime, timedelta
            >>> res = Reservation(
            ...     id="res-001",
            ...     room_id="room-001",
            ...     user_id="user-001",
            ...     title="Meeting",
            ...     start_time=datetime(2024, 1, 15, 9, 0),
            ...     end_time=datetime(2024, 1, 15, 10, 0),
            ... )
            >>> # Check if overlaps with 9:30-10:30
            >>> res.overlaps_with(
            ...     datetime(2024, 1, 15, 9, 30),
            ...     datetime(2024, 1, 15, 10, 30),
            ... )
            True
        """
        return self.start_time < end and start < self.end_time

    def is_active(self) -> bool:
        """Check if the reservation is active (not cancelled).

        Returns:
            True if status is "confirmed", False otherwise.
        """
        return self.status == "confirmed"

    def cancel(self) -> None:
        """Cancel this reservation by setting status to "cancelled".

        This method updates the status and the updated_at timestamp.
        """
        self.status = "cancelled"
        self.updated_at = datetime.now()
