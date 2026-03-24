"""Shared pytest fixtures for the test suite."""

from datetime import datetime, timedelta

import pytest

from models.reservation import Reservation
from models.room import Room


def get_valid_reservation_times(
    duration_hours: int = 1,
    days_in_future: int | None = None,
) -> tuple[datetime, datetime]:
    """Calculate valid reservation start and end times that comply with business rules.

    Business rules:
    - At least 1 hour notice (start must be > 1 hour from now)
    - Maximum 90 days advance
    - Business hours (8:00-18:00 Monday-Friday)
    - Duration between 15 minutes and 8 hours

    Args:
        duration_hours: Duration of the reservation in hours (default 1).
        days_in_future: Optional specific days in future. If None, uses minimum
            notice time (2 hours from now to ensure compliance).

    Returns:
        Tuple of (start_time, end_time) that are valid for reservation.
    """
    now = datetime.now()

    if days_in_future is not None:
        # Use specific future day at 10:00 AM
        start_time = now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(
            days=days_in_future
        )
        # If day is weekend, move to Monday
        if start_time.weekday() >= 5:  # Saturday or Sunday
            days_until_monday = 7 - start_time.weekday()
            start_time += timedelta(days=days_until_monday)
        start_time = start_time.replace(hour=10)  # 10:00 AM
    else:
        # Use minimum notice time + buffer (2 hours from now)
        start_time = now + timedelta(hours=2)
        # Ensure it's on a weekday
        if start_time.weekday() >= 5:  # Saturday or Sunday
            # Move to Monday
            days_until_monday = 7 - start_time.weekday()
            start_time += timedelta(days=days_until_monday)
            # Also move to 10:00 AM on Monday
            start_time = start_time.replace(hour=10, minute=0, second=0, microsecond=0)
        else:
            # Round up to next hour if needed, minimum 10:00 AM
            if start_time.hour < 10:
                start_time = start_time.replace(
                    hour=10, minute=0, second=0, microsecond=0
                )
            elif start_time.minute > 0:
                # Round up to next hour
                start_time = start_time.replace(
                    minute=0, second=0, microsecond=0
                ) + timedelta(hours=1)

        # Ensure start_time doesn't fall at or after business hours end (18:00)
        # Start hour must be < 18 to be valid
        if start_time.hour >= 18:
            # Move to next weekday at 10:00 AM
            start_time += timedelta(days=1)
            if start_time.weekday() >= 5:  # Saturday or Sunday
                days_until_monday = 7 - start_time.weekday()
                start_time += timedelta(days=days_until_monday)
            start_time = start_time.replace(hour=10, minute=0, second=0, microsecond=0)

    end_time = start_time + timedelta(hours=duration_hours)

    return start_time, end_time


@pytest.fixture
def sample_room() -> Room:
    """Create a sample room for testing.

    Returns:
        A Room instance with typical test data.
    """
    return Room(
        id="room-001",
        name="Conference Room A",
        capacity=10,
        location="Floor 1",
        amenities=["projector", "whiteboard"],
    )


@pytest.fixture
def sample_reservation() -> Reservation:
    """Create a sample reservation for testing.

    Note: Uses hardcoded 2024 dates for model-level tests that don't require
    business rule compliance. For service-level tests that need business rule
    compliance, use the valid_reservation_times fixture directly.

    Returns:
        A Reservation instance with typical test data.
    """
    return Reservation(
        id="res-001",
        room_id="room-001",
        user_id="user-001",
        title="Team Meeting",
        start_time=datetime(2024, 1, 15, 9, 0),
        end_time=datetime(2024, 1, 15, 10, 0),
    )


@pytest.fixture
def sample_reservation_different_time() -> Reservation:
    """Create a sample reservation at a different time for overlap testing.

    Returns:
        A Reservation instance with non-overlapping time range.
    """
    return Reservation(
        id="res-002",
        room_id="room-001",
        user_id="user-002",
        title="Afternoon Meeting",
        start_time=datetime(2024, 1, 15, 14, 0),
        end_time=datetime(2024, 1, 15, 15, 0),
    )


@pytest.fixture
def valid_reservation_times() -> tuple[datetime, datetime]:
    """Fixture providing valid reservation times that comply with business rules.

    Returns:
        Tuple of (start_time, end_time) for a 1-hour reservation.
    """
    return get_valid_reservation_times(duration_hours=1)


def get_multiple_valid_slots(
    num_slots: int,
    days_in_future: int = 1,
    slot_duration_hours: int = 1,
    start_hour: int = 9,
) -> list[tuple[datetime, datetime]]:
    """Generate multiple valid time slots on the same future weekday.

    This is useful for concurrency tests where multiple threads need
    different but valid time slots on the same day.

    Args:
        num_slots: Number of time slots to generate.
        days_in_future: Days from now to place the slots.
        slot_duration_hours: Duration of each slot in hours.
        start_hour: Starting hour for the first slot (default 9 AM).

    Returns:
        List of (start_time, end_time) tuples.
    """
    now = datetime.now()
    base_date = now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(
        days=days_in_future
    )
    # If day is weekend, move to Monday
    if base_date.weekday() >= 5:  # Saturday or Sunday
        days_until_monday = 7 - base_date.weekday()
        base_date += timedelta(days=days_until_monday)

    slots = []
    BUSINESS_END_HOUR = 18  # 6 PM
    BUSINESS_START_HOUR = start_hour

    # Each business day has this many valid hours
    hours_per_day = (
        BUSINESS_END_HOUR - BUSINESS_START_HOUR
    )  # e.g., 9 hours (9 AM to 5 PM)

    for i in range(num_slots):
        # Slot i uses hour index i within the sequence
        # Calculate how many days we've advanced and hour within that day
        days_elapsed = i // hours_per_day
        hour_index = i % hours_per_day  # 0-indexed within the day

        # Calculate actual date, skipping weekends
        current_date = base_date + timedelta(days=days_elapsed)
        while current_date.weekday() >= 5:  # Skip weekends
            current_date += timedelta(days=1)

        start = current_date.replace(
            hour=BUSINESS_START_HOUR + hour_index, minute=0, second=0, microsecond=0
        )
        end = start + timedelta(hours=slot_duration_hours)
        slots.append((start, end))

    return slots
