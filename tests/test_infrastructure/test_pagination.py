"""Tests for pagination infrastructure."""

import pytest

from infrastructure.pagination import PaginatedResult
from models.room import Room


class TestPaginatedResult:
    """Test suite for PaginatedResult."""

    def test_has_items_field(self) -> None:
        """Test PaginatedResult has items field."""
        result = PaginatedResult[Room](
            items=[],
            total=0,
            page=1,
            page_size=20,
        )
        assert hasattr(result, "items")
        assert result.items == []

    def test_has_total_field(self) -> None:
        """Test PaginatedResult has total field."""
        result = PaginatedResult[Room](
            items=[],
            total=100,
            page=1,
            page_size=20,
        )
        assert hasattr(result, "total")
        assert result.total == 100

    def test_has_page_field(self) -> None:
        """Test PaginatedResult has page field (1-indexed)."""
        result = PaginatedResult[Room](
            items=[],
            total=100,
            page=1,
            page_size=20,
        )
        assert hasattr(result, "page")
        assert result.page == 1

    def test_has_page_size_field(self) -> None:
        """Test PaginatedResult has page_size field."""
        result = PaginatedResult[Room](
            items=[],
            total=100,
            page=1,
            page_size=20,
        )
        assert hasattr(result, "page_size")
        assert result.page_size == 20

    def test_has_total_pages_field(self) -> None:
        """Test PaginatedResult has total_pages field."""
        result = PaginatedResult[Room](
            items=[],
            total=100,
            page=1,
            page_size=20,
        )
        assert hasattr(result, "total_pages")

    def test_total_pages_calculation_exact_division(self) -> None:
        """Test total_pages is calculated correctly when total divides evenly."""
        result = PaginatedResult[Room](
            items=[],
            total=100,
            page=1,
            page_size=20,
        )
        assert result.total_pages == 5

    def test_total_pages_calculation_with_remainder(self) -> None:
        """Test total_pages is calculated correctly with remainder."""
        result = PaginatedResult[Room](
            items=[],
            total=101,
            page=1,
            page_size=20,
        )
        assert result.total_pages == 6

    def test_total_pages_calculation_single_page(self) -> None:
        """Test total_pages is 1 when items fit on single page."""
        result = PaginatedResult[Room](
            items=[],
            total=5,
            page=1,
            page_size=20,
        )
        assert result.total_pages == 1

    def test_total_pages_zero_when_no_items(self) -> None:
        """Test total_pages is 0 when there are no items."""
        result = PaginatedResult[Room](
            items=[],
            total=0,
            page=1,
            page_size=20,
        )
        assert result.total_pages == 0

    def test_is_generic(self) -> None:
        """Test PaginatedResult is generic (PaginatedResult[Room])."""
        rooms = [
            Room(
                id="room-001",
                name="Conference Room A",
                capacity=10,
                location="Floor 1",
            ),
            Room(
                id="room-002",
                name="Conference Room B",
                capacity=20,
                location="Floor 2",
            ),
        ]
        result = PaginatedResult[Room](
            items=rooms,
            total=2,
            page=1,
            page_size=20,
        )
        assert result.items == rooms
        assert all(isinstance(item, Room) for item in result.items)

    def test_rejects_page_zero(self) -> None:
        """Test page=0 raises ValueError."""
        with pytest.raises(ValueError, match="Page must be at least 1"):
            PaginatedResult[Room](
                items=[],
                total=100,
                page=0,
                page_size=20,
            )

    def test_rejects_negative_page(self) -> None:
        """Test page=-1 raises ValueError."""
        with pytest.raises(ValueError, match="Page must be at least 1"):
            PaginatedResult[Room](
                items=[],
                total=100,
                page=-1,
                page_size=20,
            )

    def test_rejects_page_size_zero(self) -> None:
        """Test page_size=0 raises ValueError."""
        with pytest.raises(ValueError, match="Page size must be at least 1"):
            PaginatedResult[Room](
                items=[],
                total=100,
                page=1,
                page_size=0,
            )

    def test_rejects_negative_page_size(self) -> None:
        """Test page_size=-1 raises ValueError."""
        with pytest.raises(ValueError, match="Page size must be at least 1"):
            PaginatedResult[Room](
                items=[],
                total=100,
                page=1,
                page_size=-1,
            )

    def test_pagination_values_work_correctly(self) -> None:
        """Test pagination values work correctly when all provided."""
        result = PaginatedResult[Room](
            items=[],
            total=0,
            page=1,
            page_size=20,
        )
        assert result.page == 1
        assert result.page_size == 20
        assert result.total_pages == 0

    def test_pagination_with_items(self) -> None:
        """Test pagination with actual items."""
        rooms = [
            Room(
                id="room-001",
                name="Conference Room A",
                capacity=10,
                location="Floor 1",
            ),
        ]
        result = PaginatedResult[Room](
            items=rooms,
            total=50,
            page=1,
            page_size=20,
        )
        assert result.page == 1
        assert result.page_size == 20
        assert result.total_pages == 3  # ceil(50/20) = 3
        assert result.items == rooms
