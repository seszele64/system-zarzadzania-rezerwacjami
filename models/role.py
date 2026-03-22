"""Role enum for the Room Reservation Management System."""

from __future__ import annotations

from enum import Enum


class Role(str, Enum):
    """User role enum.

    Attributes:
        ADMIN: System administrator with full access.
        USER: Regular user with standard access.
    """

    ADMIN = "admin"
    USER = "user"
