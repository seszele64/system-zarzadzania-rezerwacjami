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


class AuthorizationError(ReservationError):
    """Base exception for authorization-related errors.

    This exception and its subclasses are used when a user
    lacks permission to perform an action.
    """

    pass


class UnauthorizedError(AuthorizationError):
    """Raised when user is not authenticated.

    Indicates the user needs to authenticate before
    performing the requested action (HTTP 401 equivalent).
    """

    pass


class ForbiddenError(AuthorizationError):
    """Raised when user is authenticated but not authorized.

    Indicates the authenticated user does not have permission
    to perform the requested action (HTTP 403 equivalent).
    """

    pass
