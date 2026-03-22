"""Custom exceptions for the Room Reservation Management System."""


class ReservationError(Exception):
    """Base exception for reservation-related errors."""

    pass


class RoomNotFoundError(ReservationError):
    """Raised when a room is not found."""

    pass


class ReservationNotFoundError(ReservationError):
    """Raised when a reservation is not found."""

    pass


class InvalidReservationError(ReservationError):
    """Raised when reservation data is invalid."""

    pass


class RoomUnavailableError(ReservationError):
    """Raised when room is not available for booking."""

    pass


class RoomReservationError(ReservationError):
    """Raised for database/general reservation errors."""

    pass


class RoomHasActiveReservationsError(ReservationError):
    """Raised when attempting to delete a room that has active reservations."""

    pass


class DuplicateRoomNameError(ReservationError):
    """Raised when attempting to create a room with a name that already exists."""

    pass


class AuthenticationError(Exception):
    """Base exception for authentication-related errors."""

    pass


class UnauthorizedError(AuthenticationError):
    """Raised when user is not authenticated (401)."""

    pass


class ForbiddenError(AuthenticationError):
    """Raised when user lacks required permissions (403)."""

    pass
