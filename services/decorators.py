"""Authorization decorators for service methods.

This module provides decorator factories that enforce authorization requirements
on service methods based on user roles and ownership.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from typing import TYPE_CHECKING, ParamSpec, TypeVar, cast

from models.exceptions import ForbiddenError, UnauthorizedError

if TYPE_CHECKING:
    from services.authorization_service import AuthorizationService


P = ParamSpec("P")
T = TypeVar("T")


def require_admin(
    auth_service: AuthorizationService | None = None,
) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """Decorator requiring admin role for the operation.

    This decorator checks that the current user has admin privileges
    before allowing the decorated method to execute.

    Can be used in two ways:
    1. @require_admin(auth_service) - Explicit auth service
    2. @require_admin - Uses self._auth_service from the instance

    Args:
        auth_service: The authorization service for permission checks.
            If None, will attempt to use self._auth_service from the instance.

    Returns:
        A decorator that enforces admin role requirement.

    Raises:
        UnauthorizedError: If current_user_id is not provided as first argument.
        ForbiddenError: If current user is not an admin.

    Example:
        >>> @require_admin(auth_service)
        ... def delete_room(self, current_user_id: str, room_id: str) -> bool:
        ...     pass
    """

    def decorator(func: Callable[P, T]) -> Callable[P, T]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            # current_user_id is first positional arg after self
            if len(args) < 2:
                raise UnauthorizedError(
                    "current_user_id is required as the first argument"
                )
            current_user_id = cast(str, args[1])  # args[0] is self

            # Get auth_service - either from closure or from self._auth_service
            effective_auth_service = auth_service
            if effective_auth_service is None:
                # Try to get from self._auth_service
                self_arg = args[0]
                effective_auth_service = getattr(self_arg, "_auth_service", None)

            if effective_auth_service is None:
                raise UnauthorizedError("AuthorizationService is not configured")

            if not effective_auth_service.is_admin(current_user_id):
                raise ForbiddenError(
                    f"Admin role required. User '{current_user_id}' is not authorized."
                )
            return func(*args, **kwargs)

        return wrapper

    return decorator


def require_auth(
    auth_service: AuthorizationService | None = None,
) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """Decorator requiring authenticated user for the operation.

    This decorator checks that the current user exists and is active
    before allowing the decorated method to execute.

    Can be used in two ways:
    1. @require_auth(auth_service) - Explicit auth service
    2. @require_auth - Uses self._auth_service from the instance

    Args:
        auth_service: The authorization service for permission checks.
            If None, will attempt to use self._auth_service from the instance.

    Returns:
        A decorator that enforces authentication requirement.

    Raises:
        UnauthorizedError: If current_user_id is not provided or user is inactive.

    Example:
        >>> @require_auth(auth_service)
        ... def create_reservation(
        ...     self, current_user_id: str, ...
        ... ) -> Reservation:
        ...     pass
    """

    def decorator(func: Callable[P, T]) -> Callable[P, T]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            # Check for current_user_id in args or kwargs
            if len(args) < 2:
                if "current_user_id" not in kwargs:
                    raise UnauthorizedError(
                        "current_user_id is required as the first argument"
                    )
                current_user_id = cast(str, kwargs["current_user_id"])
            else:
                current_user_id = cast(str, args[1])

            # Get auth_service - either from closure or from self._auth_service
            effective_auth_service = auth_service
            if effective_auth_service is None:
                # Try to get from self._auth_service
                self_arg = args[0]
                effective_auth_service = getattr(self_arg, "_auth_service", None)

            if effective_auth_service is None:
                raise UnauthorizedError("AuthorizationService is not configured")

            if not effective_auth_service.is_active_user(current_user_id):
                raise UnauthorizedError(
                    f"User '{current_user_id}' is not authenticated or is inactive."
                )
            return func(*args, **kwargs)

        return wrapper

    return decorator


def require_owner_or_admin(
    auth_service: AuthorizationService,
    get_resource_user_id: Callable[..., str | None],
) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """Decorator requiring user owns the resource or is admin.

    This decorator checks that the current user either owns the resource
    or has admin privileges before allowing the decorated method to execute.

    The resource is expected as the second positional argument after self
    and current_user_id. For methods that receive resource IDs rather than
    resource objects, the decorator will pass None to can_manage_reservation,
    which will result in ForbiddenError for non-owners.

    Args:
        auth_service: The authorization service for permission checks.
        get_resource_user_id: Function to extract user_id from resource
            (e.g., lambda res: res.user_id). If the resource cannot be
            resolved to a user_id, None is passed which will deny access
            unless the user is admin.

    Returns:
        A decorator that enforces owner or admin requirement.

    Raises:
        UnauthorizedError: If current_user_id is not provided as first arg.
        ForbiddenError: If current user is not owner and not admin.

    Example:
        >>> @require_owner_or_admin(auth_service, lambda r: r.user_id)
        ... def cancel_reservation(
        ...     self, current_user_id: str, reservation: Reservation
        ... ) -> Reservation:
        ...     pass
    """

    def decorator(func: Callable[P, T]) -> Callable[P, T]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            if len(args) < 2:
                raise UnauthorizedError(
                    "current_user_id is required as the first argument"
                )
            current_user_id = cast(str, args[1])

            # Find resource_user_id - could be in args or kwargs
            # Convention: resource is second positional arg after self
            # and current_user_id
            resource_user_id: str | None = None
            if len(args) >= 3:
                resource = args[2]
                resource_user_id = get_resource_user_id(resource)
            elif "reservation" in kwargs:
                # Extract user_id from reservation as keyword argument
                resource = kwargs["reservation"]
                resource_user_id = get_resource_user_id(resource)
            elif "reservation_id" in kwargs:
                # For cancel_reservation where only ID is passed
                # The method itself will handle fetching the resource
                resource_user_id = None  # Will be fetched by the method

            if not auth_service.can_manage_reservation(
                current_user_id, resource_user_id or ""
            ):
                raise ForbiddenError(
                    f"User '{current_user_id}' is not authorized to manage "
                    "this resource."
                )
            return func(*args, **kwargs)

        return wrapper

    return decorator


__all__ = [
    "require_admin",
    "require_auth",
    "require_owner_or_admin",
]
