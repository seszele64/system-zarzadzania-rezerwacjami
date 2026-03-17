"""Shared pytest fixtures for the test suite."""

from datetime import datetime, timedelta

import pytest

from models.room import Room, RoomStatus
from models.reservation import Reservation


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
