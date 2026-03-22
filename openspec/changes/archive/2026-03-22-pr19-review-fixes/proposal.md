# Proposal: Fix PR #19 Review Findings

## Intent (50+ chars)

This change addresses code review findings from PR #19 that identified critical issues requiring immediate fixes: repository validation gaps in time range queries and architectural violations where the UI layer bypasses the service layer for availability checking, which compromises maintainability and could lead to inconsistent behavior.

## Scope

### In Scope

- Add defensive validation to `ReservationRepository.find_by_room_and_timerange()` for time range order
- Add `check_room_availability()` method to `ReservationService` as the official availability checking interface
- Refactor `ui/pages/availability.py` to use `ReservationService` instead of direct repository access
- Add unit tests for repository validation logic
- Ensure all availability checks go through the service layer

### Out of Scope

- Changes to room repository validation (not part of this PR review)
- Changes to reservation creation/update flow validation
- UI/UX improvements beyond fixing the architecture violation
- Performance optimizations (future work)

## Approach

### Problem 1: Repository Validation Issue

The `find_by_room_and_timerange()` method in `ReservationRepository` lacks defensive validation for the time range parameters. If `start_time >= end_time` is passed, the method silently returns incorrect results instead of raising an error.

**Solution**: Add validation at the start of `find_by_room_and_timerange()` that checks `start_time < end_time` and raises `ValueError` with a clear message if the validation fails.

### Problem 2: UI Architecture Violation

The `availability.py` page directly instantiates and uses `SQLiteReservationRepository` in multiple places (`_check_room_availability()` and `_display_room_availability_card()`), bypassing the service layer entirely. This violates the clean architecture principle that UI should only interact with services, not repositories.

**Solution**:
1. Add `check_room_availability(room_id, start_time, end_time)` method to `ReservationService`
2. Refactor `availability.py` to use `ReservationService.check_room_availability()` instead of direct repository calls
3. Remove direct repository imports and usage from `availability.py`

### Testing Strategy

- Add unit tests for `find_by_room_and_timerange()` validation in `test_reservation_repository.py`
- Add unit tests for new `ReservationService.check_room_availability()` method
- Verify existing tests still pass after refactoring

## Impact

- **Risk**: Low - These are defensive fixes and refactoring with test coverage
- **Breaking Changes**: None - New method is additive, refactoring maintains same external behavior
- **Dependencies**: None - Uses existing infrastructure
