"""Tests for the Reservation model."""

from datetime import datetime, timedelta

import pytest
from pydantic import ValidationError

from models.reservation import Reservation


class TestReservation:
    """Test suite for Reservation model."""

    def test_reservation_creation(self, sample_reservation: Reservation) -> None:
        """Test successful reservation creation with valid data."""
        assert sample_reservation.id == "res-001"
        assert sample_reservation.room_id == "room-001"
        assert sample_reservation.user_id == "user-001"
        assert sample_reservation.title == "Team Meeting"
        assert sample_reservation.start_time == datetime(2024, 1, 15, 9, 0)
        assert sample_reservation.end_time == datetime(2024, 1, 15, 10, 0)
        assert sample_reservation.status == "confirmed"

    def test_reservation_validation_fails_for_invalid_time_range(self) -> None:
        """Test that reservation creation fails when end_time is before start_time."""
        with pytest.raises(ValidationError) as exc_info:
            Reservation(
                id="res-002",
                room_id="room-001",
                user_id="user-001",
                title="Invalid Meeting",
                start_time=datetime(2024, 1, 15, 10, 0),
                end_time=datetime(2024, 1, 15, 9, 0),
            )
        assert "end time" in str(exc_info.value).lower()

    def test_reservation_validation_fails_for_equal_times(self) -> None:
        """Test that reservation creation fails when start_time equals end_time."""
        same_time = datetime(2024, 1, 15, 9, 0)
        with pytest.raises(ValidationError) as exc_info:
            Reservation(
                id="res-002",
                room_id="room-001",
                user_id="user-001",
                title="Invalid Meeting",
                start_time=same_time,
                end_time=same_time,
            )
        assert "end time" in str(exc_info.value).lower()

    def test_reservation_title_validation(self) -> None:
        """Test that reservation creation fails with empty title."""
        with pytest.raises(ValidationError) as exc_info:
            Reservation(
                id="res-002",
                room_id="room-001",
                user_id="user-001",
                title="",
                start_time=datetime(2024, 1, 15, 9, 0),
                end_time=datetime(2024, 1, 15, 10, 0),
            )
        assert "title" in str(exc_info.value).lower()

    def test_reservation_title_trimming(self) -> None:
        """Test that title whitespace is stripped."""
        reservation = Reservation(
            id="res-003",
            room_id="room-001",
            user_id="user-001",
            title="  Meeting with Spaces  ",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )
        assert reservation.title == "Meeting with Spaces"

    def test_reservation_status_default(self) -> None:
        """Test that default reservation status is 'confirmed'."""
        reservation = Reservation(
            id="res-004",
            room_id="room-001",
            user_id="user-001",
            title="Default Status Meeting",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )
        assert reservation.status == "confirmed"

    def test_reservation_is_active(self, sample_reservation: Reservation) -> None:
        """Test that is_active() returns correct value based on status."""
        assert sample_reservation.is_active() is True

        cancelled_reservation = Reservation(
            id="res-005",
            room_id="room-001",
            user_id="user-001",
            title="Cancelled Meeting",
            start_time=datetime(2024, 1, 15, 11, 0),
            end_time=datetime(2024, 1, 15, 12, 0),
            status="cancelled",
        )
        assert cancelled_reservation.is_active() is False

    def test_reservation_cancel(self, sample_reservation: Reservation) -> None:
        """Test that cancel() changes status to 'cancelled' and updates timestamp."""
        original_updated_at = sample_reservation.updated_at
        sample_reservation.cancel()
        assert sample_reservation.status == "cancelled"
        assert sample_reservation.updated_at > original_updated_at

    def test_reservation_overlaps_with_exact_overlap(self) -> None:
        """Test that exact overlap returns True."""
        reservation = Reservation(
            id="res-006",
            room_id="room-001",
            user_id="user-001",
            title="Overlap Test",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )
        # Exact same time range
        assert (
            reservation.overlaps_with(
                datetime(2024, 1, 15, 9, 0),
                datetime(2024, 1, 15, 10, 0),
            )
            is True
        )

    def test_reservation_overlaps_with_partial_overlap(self) -> None:
        """Test that partial overlap returns True."""
        reservation = Reservation(
            id="res-006",
            room_id="room-001",
            user_id="user-001",
            title="Overlap Test",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )
        # Partial overlap: starts during, ends after
        assert (
            reservation.overlaps_with(
                datetime(2024, 1, 15, 9, 30),
                datetime(2024, 1, 15, 10, 30),
            )
            is True
        )
        # Partial overlap: starts before, ends during
        assert (
            reservation.overlaps_with(
                datetime(2024, 1, 15, 8, 30),
                datetime(2024, 1, 15, 9, 30),
            )
            is True
        )
        # Partial overlap: completely contains
        assert (
            reservation.overlaps_with(
                datetime(2024, 1, 15, 8, 0),
                datetime(2024, 1, 15, 11, 0),
            )
            is True
        )

    def test_reservation_overlaps_with_no_overlap(self) -> None:
        """Test that non-overlapping ranges return False."""
        reservation = Reservation(
            id="res-006",
            room_id="room-001",
            user_id="user-001",
            title="Overlap Test",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )
        # Before the reservation
        assert (
            reservation.overlaps_with(
                datetime(2024, 1, 15, 7, 0),
                datetime(2024, 1, 15, 8, 0),
            )
            is False
        )
        # After the reservation
        assert (
            reservation.overlaps_with(
                datetime(2024, 1, 15, 11, 0),
                datetime(2024, 1, 15, 12, 0),
            )
            is False
        )

    def test_reservation_overlaps_with_adjacent(self) -> None:
        """Test that adjacent time ranges (end == start) return False."""
        reservation = Reservation(
            id="res-006",
            room_id="room-001",
            user_id="user-001",
            title="Overlap Test",
            start_time=datetime(2024, 1, 15, 9, 0),
            end_time=datetime(2024, 1, 15, 10, 0),
        )
        # Adjacent: ends exactly when reservation starts
        assert (
            reservation.overlaps_with(
                datetime(2024, 1, 15, 8, 0),
                datetime(2024, 1, 15, 9, 0),
            )
            is False
        )
        # Adjacent: starts exactly when reservation ends
        assert (
            reservation.overlaps_with(
                datetime(2024, 1, 15, 10, 0),
                datetime(2024, 1, 15, 11, 0),
            )
            is False
        )
