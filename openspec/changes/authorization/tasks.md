# Tasks: Role-Based Access Control (RBAC) Authorization System

## Phase 1: Exception Classes

- [x] 1.1 Add `AuthorizationError` base exception to `models/exceptions.py`
- [x] 1.2 Add `UnauthorizedError` exception to `models/exceptions.py`
- [x] 1.3 Add `ForbiddenError` exception to `models/exceptions.py`
- [x] 1.4 Write unit tests for authorization exceptions in `tests/test_models/test_exceptions.py`

## Phase 2: Authorization Service

- [x] 2.1 Create `services/authorization_service.py` with `AuthorizationService` class
- [x] 2.2 Implement `is_admin(user_id: str) -> bool` method
- [x] 2.3 Implement `is_active_user(user_id: str) -> bool` method
- [x] 2.4 Implement `can_manage_rooms(user_id: str) -> bool` method
- [x] 2.5 Implement `can_manage_reservation(user_id: str, reservation_user_id: str) -> bool` method
- [x] 2.6 Implement `can_view_reservation(user_id: str, reservation_user_id: str) -> bool` method
- [x] 2.7 Write unit tests for `AuthorizationService` in `tests/test_services/test_authorization_service.py`

## Phase 3: Authorization Decorators

- [x] 3.1 Create `services/decorators.py` with `require_admin` decorator factory
- [x] 3.2 Create `require_auth` decorator factory
- [x] 3.3 Create `require_owner_or_admin` decorator factory
- [x] 3.4 Write unit tests for decorators in `tests/test_services/test_decorators.py`

## Phase 4: RoomService Authorization Integration

- [x] 4.1 Add `auth_service: AuthorizationService` parameter to `RoomService.__init__`
- [x] 4.2 Add `current_user_id: str` as first parameter to `create_room` method
- [x] 4.3 Apply `@require_admin` decorator to `create_room` method
- [x] 4.4 Add `current_user_id: str` as first parameter to `update_room` method
- [x] 4.5 Apply `@require_admin` decorator to `update_room` method
- [x] 4.6 Add `current_user_id: str` as first parameter to `delete_room` method
- [x] 4.7 Apply `@require_admin` decorator to `delete_room` method
- [x] 4.8 Update existing unit tests in `tests/test_services/test_room_service.py` to pass `current_user_id`
- [x] 4.9 Add new unit tests for admin-only access control in `tests/test_services/test_room_service.py`

## Phase 5: ReservationService Authorization Integration

- [ ] 5.1 Add `auth_service: AuthorizationService` parameter to `ReservationService.__init__`
- [ ] 5.2 Add `current_user_id: str` as first parameter to `create_reservation` method
- [ ] 5.3 Apply `@require_auth` decorator to `create_reservation` method
- [ ] 5.4 Add `current_user_id: str` as first parameter to `cancel_reservation` method
- [ ] 5.5 Apply `@require_owner_or_admin` decorator to `cancel_reservation` method
- [ ] 5.6 Add `current_user_id: str` as first parameter to `get_reservation` method
- [ ] 5.7 Implement ownership check in `get_reservation` method
- [ ] 5.8 Add `current_user_id: str` as first parameter to `get_all_reservations` method
- [ ] 5.9 Implement ownership filtering in `get_all_reservations` method
- [ ] 5.10 Add `current_user_id: str` as first parameter to `get_available_rooms` method
- [ ] 5.11 Apply `@require_auth` decorator to `get_available_rooms` method
- [ ] 5.12 Add `current_user_id: str` as first parameter to paginated methods
- [ ] 5.13 Update existing unit tests in `tests/test_services/test_reservation_service.py` to pass `current_user_id`
- [ ] 5.14 Add new unit tests for authorization access control in `tests/test_services/test_reservation_service.py`

## Phase 6: Service Exports

- [ ] 6.1 Update `services/__init__.py` to export `AuthorizationService`
- [ ] 6.2 Update `services/__init__.py` to export authorization exceptions and decorators

## Phase 7: Integration & Validation

- [ ] 7.1 Run full test suite to verify no regressions
- [ ] 7.2 Run ruff linting and fix any issues
- [ ] 7.3 Run mypy type checking and fix any issues
- [ ] 7.4 Validate OpenSpec change with `openspec validate authorization --strict`

## Summary

| Phase | Description | Task Count |
|-------|-------------|------------|
| 1 | Exception Classes | 4 |
| 2 | Authorization Service | 7 |
| 3 | Authorization Decorators | 4 |
| 4 | RoomService Authorization | 9 |
| 5 | ReservationService Authorization | 15 |
| 6 | Service Exports | 2 |
| 7 | Integration & Validation | 4 |
| **Total** | | **45** |
