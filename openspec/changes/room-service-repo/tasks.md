# Tasks: Room Service Repository Improvements

## Phase 1: Exception Classes

- [x] 1.1 Add `RoomHasActiveReservationsError` to `models/exceptions.py`
- [x] 1.2 Add `DuplicateRoomNameError` to `models/exceptions.py`

## Phase 2: Repository Base Interfaces

- [x] 2.1 Add abstract method `exists_by_name(name: str, exclude_id: str | None) -> bool` to `RoomRepository` in `repositories/base.py`
- [x] 2.2 Add abstract method `has_active_reservations(room_id: str) -> bool` to `ReservationRepository` in `repositories/base.py`

## Phase 3: RoomRepository Implementation

- [x] 3.1 Implement `exists_by_name` in `SQLiteRoomRepository` with case-insensitive LOWER() comparison
- [x] 3.2 Modify `get_by_name` in `SQLiteRoomRepository` to use case-insensitive comparison (update existing implementation)
- [x] 3.3 Write unit tests for `exists_by_name` in `tests/test_repositories/test_room_repository.py`
- [x] 3.4 Write unit tests for case-insensitive `get_by_name` in `tests/test_repositories/test_room_repository.py`

## Phase 4: ReservationRepository Implementation

- [x] 4.1 Implement `has_active_reservations` in `SQLiteReservationRepository`
- [x] 4.2 Write unit tests for `has_active_reservations` in `tests/test_repositories/test_reservation_repository.py`

## Phase 5: RoomService - Audit Trail

- [x] 5.1 Add `created_by: str | None = None` parameter to `create_room` method signature
- [x] 5.2 Add `updated_by: str | None = None` parameter to `update_room` method signature
- [x] 5.3 Store `created_by` in Room model during `create_room`
- [x] 5.4 Store `updated_by` in Room model during `update_room`
- [x] 5.5 Write unit tests for audit field tracking in `tests/test_services/test_room_service.py`

## Phase 6: RoomService - Duplicate Name Validation

- [x] 6.1 Add name uniqueness check in `create_room` before saving
- [x] 6.2 Add name uniqueness check in `update_room` before saving
- [x] 6.3 Raise `DuplicateRoomNameError` when duplicate found
- [x] 6.4 Write unit tests for duplicate name validation in `tests/test_services/test_room_service.py`

## Phase 7: RoomService - Deletion Prevention

- [x] 7.1 Add `ReservationRepository` dependency to `RoomService` (constructor update)
- [x] 7.2 Add active reservation check in `delete_room` before deletion
- [x] 7.3 Raise `RoomHasActiveReservationsError` when active reservations exist
- [x] 7.4 Write unit tests for deletion prevention in `tests/test_services/test_room_service.py`

## Phase 8: Integration & Validation

- [x] 8.1 Run full test suite to verify no regressions
- [x] 8.2 Run ruff linting and fix any issues
- [x] 8.3 Run mypy type checking and fix any issues
- [x] 8.4 Validate OpenSpec change is complete

## Summary

| Phase | Description | Task Count |
|-------|-------------|------------|
| 1 | Exception Classes | 2 |
| 2 | Repository Base Interfaces | 2 |
| 3 | RoomRepository Implementation | 4 |
| 4 | ReservationRepository Implementation | 2 |
| 5 | RoomService Audit Trail | 5 |
| 6 | RoomService Duplicate Name Validation | 4 |
| 7 | RoomService Deletion Prevention | 4 |
| 8 | Integration & Validation | 4 |
| **Total** | | **27** |
