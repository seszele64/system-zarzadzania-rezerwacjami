# Tasks

## 1. Repository Validation Fix

- [x] Add time range validation to `find_by_room_and_timerange()` in `repositories/reservation_repository.py`
- [x] Add docstring with raises documentation for `ValueError`
- [x] Add unit tests for invalid time range rejection
- [x] Verify existing tests still pass

## 2. Service Layer - Availability Check Method

- [x] Add `check_room_availability()` method to `ReservationService` in `services/reservation_service.py`
- [x] Add `find_conflicts()` method to `ReservationService` for retrieving conflicting reservations
- [x] Add docstrings with type hints and raises documentation
- [x] Add unit tests for new service methods

## 3. Service Layer - Tests

- [x] Add test: `check_room_availability()` returns `True` when room has no conflicts
- [x] Add test: `check_room_availability()` returns `False` when room has overlapping reservation
- [x] Add test: `check_room_availability()` raises `RoomNotFoundError` for non-existent room
- [x] Add test: `check_room_availability()` raises `ValueError` for invalid time range
- [x] Add test: `find_conflicts()` returns list of overlapping reservations

## 4. UI Layer Refactor

- [x] Refactor `_check_room_availability()` in `ui/pages/availability.py` to use `ReservationService`
- [x] Refactor `_display_room_availability_card()` in `ui/pages/availability.py` to use `ReservationService`
- [x] Remove direct `SQLiteReservationRepository` instantiation from `availability.py`
- [x] Update imports to remove repository imports from `availability.py`
- [x] Verify UI functionality works correctly

## 5. Repository Tests - Validation

- [x] Add test: `find_by_room_and_timerange()` raises `ValueError` when `start_time == end_time`
- [x] Add test: `find_by_room_and_timerange()` raises `ValueError` when `start_time > end_time`
- [x] Add test: `find_by_room_and_timerange()` works correctly with valid time range

## 6. Verification

- [x] Run full test suite - all tests pass
- [x] Run ruff linter - no new issues
- [x] Run mypy type checker - no new issues
- [x] Manual testing of availability page in Streamlit

> **Note:** Minor architectural inconsistency remains - room data is queried directly via `room_repo.get_all()`. This is acceptable as there's no `RoomService` and the queries are simple reads. The critical violation (reservation operations bypassing service layer) is fixed.
