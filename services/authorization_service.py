"""Authorization service for role-based access control.

This module provides the AuthorizationService class which centralizes
permission checking logic for the reservation system.
"""

from __future__ import annotations

from models.role import Role
from repositories import UserRepository


class AuthorizationService:
    """Service for checking user permissions.

    This service provides methods to check if a user has permission
    to perform specific actions based on their role and ownership.

    Attributes:
        _user_repo: The repository for user data access.

    Example:
        >>> from repositories import UserRepository
        >>> auth_service = AuthorizationService(user_repo)
        >>> auth_service.is_admin("user-001")
        False
        >>> auth_service.can_manage_reservation("user-001", "user-001")
        True
    """

    def __init__(self, user_repo: UserRepository) -> None:
        """Initialize the authorization service.

        Args:
            user_repo: The repository for user data access.

        Raises:
            TypeError: If user_repo is None.
        """
        if user_repo is None:
            raise TypeError("user_repo cannot be None")
        self._user_repo = user_repo

    def is_admin(self, user_id: str) -> bool:
        """Check if user has Admin role.

        Args:
            user_id: The unique identifier of the user.

        Returns:
            True if user is admin, False otherwise.
        """
        user = self._user_repo.get(user_id)
        return user is not None and user.role == Role.ADMIN

    def is_active_user(self, user_id: str) -> bool:
        """Check if user exists and is active.

        Args:
            user_id: The unique identifier of the user.

        Returns:
            True if user exists and is active, False otherwise.
        """
        user = self._user_repo.get(user_id)
        return user is not None and user.is_active

    def can_manage_rooms(self, user_id: str) -> bool:
        """Check if user can create/update/delete rooms.

        Only admins can manage rooms.

        Args:
            user_id: The unique identifier of the user.

        Returns:
            True if user can manage rooms, False otherwise.
        """
        return self.is_admin(user_id)

    def can_manage_reservation(self, user_id: str, reservation_user_id: str) -> bool:
        """Check if user can manage a specific reservation.

        Admins can manage any reservation. Regular users can only
        manage their own reservations.

        Args:
            user_id: The unique identifier of the user performing the action.
            reservation_user_id: The unique identifier of the reservation owner.

        Returns:
            True if user can manage the reservation, False otherwise.
        """
        if self.is_admin(user_id):
            return True
        return user_id == reservation_user_id

    def can_view_reservation(self, user_id: str, reservation_user_id: str) -> bool:
        """Check if user can view a specific reservation.

        Admins can view any reservation. Regular users can only
        view their own reservations.

        Args:
            user_id: The unique identifier of the user.
            reservation_user_id: The unique identifier of the reservation owner.

        Returns:
            True if user can view the reservation, False otherwise.
        """
        return self.can_manage_reservation(user_id, reservation_user_id)
