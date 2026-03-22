# Proposal: Role-Based Access Control (RBAC) Authorization System

## Intent

This change implements a role-based access control (RBAC) system to secure the Room Reservation Management System. The system currently lacks proper authorization checks at the service layer, meaning any user can perform any action regardless of their role. This change will:

1. Restrict administrative operations (room management, user management) to Admin role only
2. Allow regular users to only manage their own reservations
3. Provide clear authorization error messages when access is denied
4. Enable future extensibility for additional roles and permissions

## Scope

### In scope:
- Creating `AuthorizationService` to handle permission checks
- Defining authorization decorators (`@require_admin`, `@require_auth`) for service methods
- Adding authorization checks to `RoomService` methods (create, update, delete rooms restricted to Admin)
- Adding authorization checks to `ReservationService` methods (users can only cancel their own reservations)
- Creating `AuthorizationError` base exception with `ForbiddenError` and `UnauthorizedError` subclasses
- Integration with existing `User` model and `Role` enum
- Service method signatures accepting `current_user_id` parameter for authorization context

### Out of scope:
- Authentication (user login/session management handled separately)
- User management CRUD operations (admin panel for users)
- UI-level authorization (handled in separate change)
- Database schema changes for permissions (using existing User/Role model)
- Integration with API layer / HTTP middleware

## Approach

### Architecture

The authorization system follows a decorator-based approach that can be applied to service methods:

```
┌─────────────────────────────────────────────────────────────┐
│                      Service Layer                          │
│  ┌─────────────────┐    ┌──────────────────────────────┐   │
│  │ RoomService     │    │ ReservationService           │   │
│  │ - create_room   │    │ - create_reservation         │   │
│  │ - update_room   │    │ - cancel_reservation         │   │
│  │ - delete_room   │    │ - get_reservation            │   │
│  └────────┬────────┘    └──────────────┬───────────────┘   │
│           │                            │                    │
│           │    ┌───────────────────────┘                    │
│           │    │                                             │
│           ▼    ▼                                             │
│  ┌─────────────────────────────────────────────────────┐    │
│  │           Authorization Decorators                    │    │
│  │  @require_admin  @require_auth  @require_owner        │    │
│  └─────────────────────────────────────────────────────┘    │
│                          │                                  │
│                          ▼                                  │
│  ┌─────────────────────────────────────────────────────┐    │
│  │          AuthorizationService                         │    │
│  │  - check_permission(user, action, resource)          │    │
│  │  - is_admin(user) -> bool                            │    │
│  │  - can_modify_resource(user, resource) -> bool       │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

### Implementation Details

#### 1. Authorization Service (`services/authorization_service.py`)

The `AuthorizationService` provides centralized permission checking:

```python
class AuthorizationService:
    def __init__(self, user_repository: UserRepository) -> None:
        self._user_repo = user_repository

    def is_admin(self, user_id: str) -> bool:
        """Check if user has Admin role."""
        user = self._user_repo.get(user_id)
        return user is not None and user.role == Role.ADMIN

    def can_manage_rooms(self, user_id: str) -> bool:
        """Check if user can create/update/delete rooms."""
        return self.is_admin(user_id)

    def can_manage_reservation(self, user_id: str, reservation_user_id: str) -> bool:
        """Check if user can manage a specific reservation."""
        return self.is_admin(user_id) or user_id == reservation_user_id
```

#### 2. Authorization Decorators (`services/decorators.py`)

Decorators provide clean authorization enforcement:

```python
def require_admin(auth_service: AuthorizationService) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """Decorator factory requiring admin role."""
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
                raise ForbiddenError("Admin role required for this operation")
            return func(*args, **kwargs)
        return wrapper
    return decorator

def require_auth(auth_service: AuthorizationService) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """Decorator factory requiring authenticated user."""
    def decorator(func: Callable[P, T]) -> Callable[P, T]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            if len(args) < 2:
                raise UnauthorizedError(
                    "current_user_id is required as the first argument"
                )
            current_user_id = args[1]

            if current_user_id is None:
                raise UnauthorizedError("Authentication required")
            return func(*args, **kwargs)
        return wrapper
    return decorator

def require_owner_or_admin(
    auth_service: AuthorizationService,
    get_resource_user_id: Callable[..., str | None],
) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """Decorator factory requiring user owns the resource or is admin."""
    # Resource user_id must be passed as kwarg or second arg after current_user_id
    pass
```

#### 3. Exception Hierarchy (`models/exceptions.py`)

```
Exception (Python built-in)
└── AuthorizationError (base for auth-related errors)
    ├── UnauthorizedError (401 - not authenticated)
    └── ForbiddenError (403 - authenticated but not authorized)
```

#### 4. Service Integration

**RoomService changes:**
- `create_room(current_user_id: str, ...)` - Add `current_user_id` as first param, decorated with `@require_admin`
- `update_room(current_user_id: str, room_id: str, ...)` - Add `current_user_id`, decorated with `@require_admin`
- `delete_room(current_user_id: str, room_id: str)` - Add `current_user_id`, decorated with `@require_admin`
- `get_room`, `get_all_rooms` - No authorization required (public read)

**ReservationService changes:**
- `create_reservation(current_user_id: str, ...)` - Add `current_user_id` as first param, decorated with `@require_auth`
- `cancel_reservation(current_user_id: str, reservation_id: str, ...)` - Decorated with `@require_owner_or_admin`
- `get_reservation(current_user_id: str, ...)` - Decorated with `@require_auth`, returns own or any if admin
- `get_all_reservations(current_user_id: str, ...)` - Returns own reservations unless admin

### File Changes

| File | Change Type | Description |
|------|-------------|-------------|
| `models/exceptions.py` | MODIFY | Add AuthorizationError, UnauthorizedError, ForbiddenError |
| `services/__init__.py` | MODIFY | Export new authorization classes |
| `services/authorization_service.py` | ADD | Centralized authorization logic |
| `services/decorators.py` | ADD | Permission enforcement decorators |
| `services/room_service.py` | MODIFY | Add authorization checks to mutating methods |
| `services/reservation_service.py` | MODIFY | Add authorization checks to methods |
| `tests/test_services/test_authorization_service.py` | ADD | Unit tests for authorization |
| `tests/test_services/test_room_service.py` | MODIFY | Update tests for authorization |
| `tests/test_services/test_reservation_service.py` | MODIFY | Update tests for authorization |
