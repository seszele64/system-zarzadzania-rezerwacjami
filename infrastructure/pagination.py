"""Pagination infrastructure for paginated query results."""

from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, field_validator

T = TypeVar("T")


class PaginatedResult(BaseModel, Generic[T]):
    """Generic paginated result container.

    Attributes:
        items: List of items for the current page.
        total: Total count of items across all pages.
        page: Current page number (1-indexed).
        page_size: Number of items per page.
        total_pages: Computed total number of pages.
    """

    items: list[T]
    total: int
    page: int
    page_size: int

    @property
    def total_pages(self) -> int:
        """Calculate total pages from total items and page size.

        Returns:
            Total number of pages, minimum 1 if there are any items.
        """
        if self.total == 0:
            return 0
        return (self.total + self.page_size - 1) // self.page_size

    @field_validator("page")
    @classmethod
    def validate_page(cls, v: int) -> int:
        """Validate that page number is at least 1.

        Args:
            v: The page number to validate.

        Returns:
            The validated page number.

        Raises:
            ValueError: If page is less than 1.
        """
        if v < 1:
            raise ValueError("Page must be at least 1")
        return v

    @field_validator("page_size")
    @classmethod
    def validate_page_size(cls, v: int) -> int:
        """Validate that page size is at least 1.

        Args:
            v: The page size to validate.

        Returns:
            The validated page size.

        Raises:
            ValueError: If page_size is less than 1.
        """
        if v < 1:
            raise ValueError("Page size must be at least 1")
        return v
