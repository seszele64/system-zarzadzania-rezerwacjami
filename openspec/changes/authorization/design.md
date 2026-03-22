# Design: Role-Based Access Control (RBAC) Authorization System

## Context

The Room Reservation Management System currently lacks authorization checks at the service layer. Any user can perform any action regardless of their role. This design document outlines the implementation of a role-based access control (RBAC) system that:

1. Restricts administrative operations to users with the Admin role
2. Ensures regular users can only manage their own reservations
3. Uses a decorator-based approach for clean, declarative authorization
4. Integrates with existing User model and Role enum

### Current State
- `User` model exists with `id`, `name`, `email`, `role`, `is_active` fields
- `Role` enum exists with `ADMIN` and `USER` values
- `RoomService` provides room CRUD operations without authorization checks
- `ReservationService` provides reservation operations without authorization checks

### Constraints
- Service method signatures must accept `current_user_id` as first parameter for context
- Existing service methods will have breaking signature changes
- Must integrate with existing repository pattern
- No authentication implementation (assumes user_id is validated upstream)

## Goals / Non-Goals

**Goals:**
- Implement authorization decorators for clean, declarative permission enforcement
- Centralize authorization logic in `AuthorizationService`
- Restrict room management operations (create, update, delete) to Admin role only
- Ensure users can only cancel their own reservations
- Provide clear error messages for authorization failures
- Maintain backward compatibility where possible

**Non-Goals:**
- User authentication/login functionality
- User CRUD operations (admin panel)
- UI-level authorization
- Database schema changes
- API/HTTP middleware integration
- OAuth/JWT token handling

## Decisions

### Decision 1: Decorator-Based Authorization

**Chosen Approach:** Use Python decorators to enforce authorization at the service method level.

**Rationale:**
- Clear, declarative authorization rules directly on methods
- Separates authorization logic from business logic
- Easy to understand which permissions each method requires
- Allows stacking multiple authorization rules

**Alternative Considered:** Middleware-based approach where authorization is checked before method dispatch.
- Rejected because it would require significant restructuring of service layer
- Less explicit about what authorization each method requires

### Decision 2: Pass `current_user_id` as First Parameter

**Chosen Approach:** Add `current_user_id: str` as first parameter to all protected service methods.

**Rationale:**
- Clear contract about who is making the request
- Allows service methods to reference the current user for ownership checks
- Simple to implement and understand
- Type-safe (str, not Optional)

**Alternative Considered:** Store current user in a context variable (thread-local or contextvars).
- Rejected because it makes testing harder
- Less explicit about dependencies
- Can cause issues with async code

### Decision 3: Authorization Service with User Repository

**Chosen Approach:** Create `AuthorizationService` that accepts `UserRepository` for user lookups.

**Rationale:**
- Centralizes permission logic
- Easy to mock for testing
- Can be extended with more complex permission rules in the future
- Keeps service classes focused on their primary responsibility

**Alternative Considered:** Embed authorization checks directly in each service.
- Rejected because it duplicates authorization logic across services
- Harder to maintain consistent permission rules

### Decision 4: Exception Hierarchy

**Chosen Approach:** Use `ForbiddenError` for authorization failures (403), `UnauthorizedError` for authentication failures (401).

**Rationale:**
- Follows HTTP semantics even though we're in the service layer
- `ForbiddenError` indicates authenticated but not authorized
- Allows callers to distinguish between auth and authz failures
- Aligns with existing `ReservationError` pattern

## Risks / Trade-offs

| Risk | Impact | Mitigation |
|------|--------|------------|
| Breaking API changes to service methods | Medium | Deprecation period if called externally; update all call sites |
| Performance overhead of user lookup | Low | Cache user lookups within request context |
| Testing complexity increases | Medium | Create mock `UserRepository` fixtures; authorization-specific test helpers |
| Future role additions may require refactoring | Low | Design allows adding new permission methods to `AuthorizationService` |

## Technical Approach

### New Files to Create

#### 1. `services/authorization_service.py`

```python
"""Authorization service for role-based access control."""

from __future__ import annotations

from models.role import Role
from models.user import User
from repositories import UserRepository


class AuthorizationService:
    """Service for checking user permissions.

    This service provides methods to check if a user has permission
    to perform specific actions based on their role.

    Attributes:
        _user_repo: The repository for user data access.
    """

    def __init__(self, user_repo: UserRepository) -> None:
        """Initialize the authorization service.

        Args:
            user_repo: The repository for user data access.
        """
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
```

#### 2. `services/decorators.py`

```python
"""Authorization decorators for service methods."""

from __future__ import annotations

from functools import wraps
from typing import TYPE_CHECKING, Callable, ParamSpec, TypeVar

if TYPE_CHECKING:
    from services.authorization_service import AuthorizationService


P = ParamSpec("P")
T = TypeVar("T")


def require_admin(auth_service: AuthorizationService) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """Decorator requiring admin role for the operation.

    Args:
        auth_service: The authorization service for permission checks.

    Returns:
        A decorator that enforces admin role requirement.
    """
    def decorator(func: Callable[P, T]) -> Callable[P, T]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            # current_user_id is first positional arg after self
            if len(args) < 2:
                raise UnauthorizedError(
                    "current_user_id is required as the first argument"
                )
            current_user_id = args[1]  # args[0] is self

            if not auth_service.is_admin(current_user_id):
                raise ForbiddenError(
                    f"Admin role required. User '{current_user_id}' is not authorized."
                )
            return func(*args, **kwargs)
        return wrapper
    return decorator


def require_auth(auth_service: AuthorizationService) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """Decorator requiring authenticated user for the operation.

    Args:
        auth_service: The authorization service for permission checks.

    Returns:
        A decorator that enforces authentication requirement.
    """
    def decorator(func: Callable[P, T]) -> Callable[P, T]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            if len(args) < 2:
                raise UnauthorizedError(
                    "current_user_id is required as the first argument"
                )
            current_user_id = args[1]

            if not auth_service.is_active_user(current_user_id):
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

    Args:
        auth_service: The authorization service for permission checks.
        get_resource_user_id: Function to extract user_id from resource
            (e.g., lambda res: res.user_id).

    Returns:
        A decorator that enforces owner or admin requirement.
    """
    def decorator(func: Callable[P, T]) -> Callable[P, T]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            if len(args) < 2:
                raise UnauthorizedError(
                    "current_user_id is required as the first argument"
                )
            current_user_id = args[1]

            # Find resource_user_id - could be in args or kwargs
            # Convention: resource is second positional arg after self and current_user_id
            resource_user_id: str | None = None
            if len(args) >= 3:
                resource = args[2]
                resource_user_id = get_resource_user_id(resource)
            elif "reservation_id" in kwargs or "reservation" in kwargs:
                # For cancel_reservation, need to look up reservation
                resource_user_id = None  # Will be fetched by the method

            if not auth_service.can_manage_reservation(current_user_id, resource_user_id or ""):
                raise ForbiddenError(
                    f"User '{current_user_id}' is not authorized to manage this resource."
                )
            return func(*args, **kwargs)
        return wrapper
    return decorator
```

### Modified Files

#### 1. `models/exceptions.py` - Add Authorization Exceptions

```python
# Add to existing exceptions file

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
```

#### 2. `services/room_service.py` - Add Authorization

```python
# Add import
from services.decorators import require_admin, AuthorizationError

# Modify __init__ to accept authorization_service
def __init__(
    self,
    room_repo: RoomRepository,
    reservation_repo: ReservationRepository,
    auth_service: AuthorizationService | None = None,
) -> None:
    self._room_repo = room_repo
    self._reservation_repo = reservation_repo
    self._auth_service = auth_service

# Modify create_room
@require_admin(auth_service)
def create_room(
    self,
    current_user_id: str,  # ADDED
    name: str,
    capacity: int,
    location: str,
    amenities: list[str] | None = None,
    created_by: str | None = None,
) -> Room:
    # ... implementation unchanged ...

# Modify update_room
@require_admin(auth_service)
def update_room(
    self,
    current_user_id: str,  # ADDED
    room_id: str,
    updated_by: str | None = None,
    **kwargs,
) -> Room:
    # ... implementation unchanged ...

# Modify delete_room
@require_admin(auth_service)
def delete_room(self, current_user_id: str, room_id: str) -> bool:  # ADDED current_user_id
    # ... implementation unchanged ...

# Read operations remain unchanged (no auth required)
def get_room(self, room_id: str) -> Room | None: ...
def get_all_rooms(self, include_inactive: bool = False) -> list[Room]: ...
```

#### 3. `services/reservation_service.py` - Add Authorization

```python
# Add imports
from services.decorators import require_auth, require_owner_or_admin, UnauthorizedError, ForbiddenError

# Modify __init__ to accept authorization_service
def __init__(
    self,
    reservation_repo: ReservationRepository,
    room_repo: RoomRepository,
    validator: BusinessRulesValidator | None = None,
    auth_service: AuthorizationService | None = None,  # ADDED
) -> None:
    # ... existing init ...
    self._auth_service = auth_service

# Modify create_reservation
@require_auth(auth_service)
def create_reservation(
    self,
    current_user_id: str,  # ADDED - now first param after self
    room_id: str,
    start_time: datetime,
    end_time: datetime,
    title: str,
    created_by: str | None = None,
) -> Reservation:
    # ... implementation unchanged ...

# Modify cancel_reservation
@require_owner_or_admin(auth_service, lambda res: res.user_id if res else None)
def cancel_reservation(
    self,
    current_user_id: str,  # ADDED
    reservation_id: str,
    updated_by: str | None = None,
) -> Reservation:
    # Implementation fetches reservation and checks ownership
    # ... implementation unchanged ...

# Modify get_reservation - returns reservation if user owns it or is admin
def get_reservation(self, current_user_id: str, reservation_id: str) -> Reservation | None:  # ADDED current_user_id
    reservation = self._reservation_repo.get(reservation_id)
    if reservation is None:
        return None
    # Check if user can view this reservation
    if not self._auth_service.can_view_reservation(current_user_id, reservation.user_id):
        raise ForbiddenError(f"User '{current_user_id}' is not authorized to view this reservation.")
    return reservation

# Modify get_all_reservations - returns filtered list
def get_all_reservations(
    self,
    current_user_id: str,  # ADDED
    active_only: bool = True,
) -> list[Reservation]:
    all_reservations = self._reservation_repo.get_all()
    if active_only:
        all_reservations = [r for r in all_reservations if r.status == "confirmed"]
    # If admin, return all. If user, filter to own reservations
    if not self._auth_service.is_admin(current_user_id):
        all_reservations = [r for r in all_reservations if r.user_id == current_user_id]
    return all_reservations

# Similar changes for paginated methods
```

### Dependencies

| Dependency | Change Type | Reason |
|------------|-------------|--------|
| `models/exceptions.py` | MODIFY | Add authorization exception classes |
| `models/role.py` | None | Already has Role enum |
| `models/user.py` | None | Already has User model |
| `repositories/user_repository.py` | ADD | Needed by AuthorizationService to look up users |

### Testing Strategy

#### Unit Tests
1. `test_authorization_service.py` - Test all permission check methods
2. `test_decorators.py` - Test decorator behavior with mock services
3. `test_room_service.py` - Update existing tests, add auth failure tests
4. `test_reservation_service.py` - Update existing tests, add auth failure tests

#### Integration Tests
1. Test full flow with real repositories
2. Test concurrent authorization checks
3. Test error propagation through service layers

## Migration Plan

### Phase 1: Exception Classes (Day 1)
1. Add `AuthorizationError`, `UnauthorizedError`, `ForbiddenError` to `models/exceptions.py`
2. Add tests for exception hierarchy

### Phase 2: Authorization Service (Day 1)
1. Create `services/authorization_service.py`
2. Create `services/decorators.py`
3. Add `UserRepository` interface if not exists
4. Write unit tests

### Phase 3: Service Integration (Day 2)
1. Update `RoomService` with `current_user_id` parameters and decorators
2. Update `ReservationService` with `current_user_id` parameters and decorators
3. Update all service method calls in codebase
4. Update UI pages to pass current user ID

### Phase 4: Validation (Day 2)
1. Run full test suite
2. Fix any linting/type issues
3. Validate OpenSpec change

### Rollback
- If issues arise, revert service changes and remove decorator usage
- Authorization exceptions can remain in place (no harm if not raised)
- UserRepository can remain (may be useful for future features)

## Open Questions

1. **Should we cache user lookups?** For high-traffic scenarios, caching could improve performance but adds complexity. Initial implementation will not include caching.

2. **How to handle service initialization without auth_service?** Default to a NoOp authorization service that allows all operations for backward compatibility during transition.

3. **Should read operations require authentication?** Currently read operations (get_room, get_all_rooms, get_reservation) are public. Decide if this is acceptable or if they should require at least authentication.
