# Design: PR #19 Review Fixes

## Overview

This document outlines the technical design for addressing review findings from PR #19, specifically:
1. Adding defensive validation to `ReservationRepository.find_by_room_and_timerange()`
2. Refactoring `availability.py` to use the service layer instead of direct repository access

## Architecture

### Current Architecture (Violations)

```
┌─────────────────────────────────────────────────────────────┐
│                    UI Layer (Streamlit)                      │
│  ui/pages/availability.py                                   │
│    - Directly uses SQLiteReservationRepository               │
│    - Bypasses ReservationService                            │
└─────────────────────────────────────────────────────────────┘
                           │                                     ▲
                           │                                     │
                           ▼                                     │
┌─────────────────────────────────────────────────────────────┐
│              Repository Layer (Data Access)                  │
│  repositories/reservation_repository.py                      │
│    - find_by_room_and_timerange() has NO validation          │
└─────────────────────────────────────────────────────────────┘
```

### Target Architecture (Fixed)

```
┌─────────────────────────────────────────────────────────────┐
│                    UI Layer (Streamlit)                      │
│  ui/pages/availability.py                                   │
│    - Uses ReservationService.check_room_availability()       │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│              Service Layer (Business Logic)                  │
│  services/reservation_service.py                            │
│    - check_room_availability()                              │
│    - All business rules in one place                        │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│              Repository Layer (Data Access)                  │
│  repositories/reservation_repository.py                     │
│    - find_by_room_and_timerange() WITH validation           │
└─────────────────────────────────────────────────────────────┘
```

## Technical Design

### 1. Repository Validation Fix

#### Problem

The `find_by_room_and_timerange()` method in `ReservationRepository` does not validate that `start_time < end_time`. This can lead to:
- Silent incorrect results when invalid time ranges are passed
- Potential security issues if input is not properly validated
- Inconsistent behavior across the application

#### Solution

Add defensive validation at the start of `find_by_room_and_timerange()`:

```python
def find_by_room_and_timerange(
    self,
    room_id: str,
    start_time: datetime,
    end_time: datetime,
    active_only: bool = True,
) -> list[Reservation]:
    """Find reservations for a room within a time range.
    
    Args:
        room_id: The room identifier to search for.
        start_time: The start of the time range.
        end_time: The end of the time range.
        active_only: If True, only check confirmed reservations.
            Defaults to True.
    
    Returns:
        List of overlapping reservations.
    
    Raises:
        ValueError: If start_time is not before end_time.
    """
    # Validate time range order
    if start_time >= end_time:
        raise ValueError(
            f"Invalid time range: start_time ({start_time}) "
            f"must be before end_time ({end_time})"
        )
    
    # ... rest of implementation
```

#### Benefits

- **Fail-fast**: Invalid inputs are caught immediately at the boundary
- **Clear error messages**: Developers and users understand what went wrong
- **Defense in depth**: Multiple layers validate input, not just UI

### 2. Service Layer Method

#### Problem

The UI directly uses `SQLiteReservationRepository`, bypassing business logic in `ReservationService`. This means:
- Duplicate validation logic in UI
- Potential for inconsistent behavior
- Violation of separation of concerns

#### Solution

Add `check_room_availability()` to `ReservationService`:

```python
def check_room_availability(
    self,
    room_id: str,
    start_time: datetime,
    end_time: datetime,
) -> bool:
    """Check if a room is available for the given time range.
    
    This method validates the room exists and has no overlapping
    confirmed reservations for the specified time range.
    
    Args:
        room_id: The unique identifier of the room.
        start_time: The start of the time range to check.
        end_time: The end of the time range to check.
    
    Returns:
        True if the room is available, False otherwise.
    
    Raises:
        RoomNotFoundError: If the room does not exist.
        ValueError: If start_time is not before end_time.
    """
    # Validate room exists
    room = self._room_repo.get(room_id)
    if room is None:
        raise RoomNotFoundError(f"Room '{room_id}' not found")
    
    # Check for overlapping reservations
    # Repository will raise ValueError if time range is invalid
    overlapping = self._reservation_repo.find_by_room_and_timerange(
        room_id=room_id,
        start_time=start_time,
        end_time=end_time,
        active_only=True,
    )
    
    return len(overlapping) == 0
```

### 3. UI Layer Refactoring

#### Problem

`ui/pages/availability.py` directly instantiates and uses `SQLiteReservationRepository` in multiple places:

1. `_check_room_availability()` function (lines 61-68)
2. `_display_room_availability_card()` function (lines 236-243)

#### Solution

Refactor `availability.py` to use `ReservationService`:

**Before (in `_check_room_availability`):**
```python
def _check_room_availability(
    room: Room,
    start_time: datetime,
    end_time: datetime,
) -> bool:
    if room.status != RoomStatus.ACTIVE:
        return False

    with get_session() as session:
        reservation_repo = SQLiteReservationRepository(session)  # BAD: Direct repo access
        overlapping = reservation_repo.find_by_room_and_timerange(...)
        return len(overlapping) == 0
```

**After:**
```python
def _check_room_availability(
    room: Room,
    start_time: datetime,
    end_time: datetime,
) -> bool:
    if room.status != RoomStatus.ACTIVE:
        return False

    try:
        service = _get_services()
        return service.check_room_availability(room.id, start_time, end_time)
    except (RoomNotFoundError, ValueError):
        return False
```

Similarly for `_display_room_availability_card()`:

**Before:**
```python
with get_session() as session:
    reservation_repo = SQLiteReservationRepository(session)  # BAD
    conflicts = reservation_repo.find_by_room_and_timerange(...)

if conflicts:
    st.write("**Conflicting Reservations:**")
    ...
```

**After:**
```python
service = _get_services()
conflicts = service.find_conflicts(room.id, start_time, end_time)  # Need to add this method
```

**Note**: We need to add a `find_conflicts()` method to `ReservationService` to get the conflicting reservations for display purposes.

### 4. New Service Method for Conflict Retrieval

Add a method to get conflicting reservations (needed for displaying which reservations conflict):

```python
def find_conflicts(
    self,
    room_id: str,
    start_time: datetime,
    end_time: datetime,
) -> list[Reservation]:
    """Find reservations that conflict with the given time range.
    
    Args:
        room_id: The unique identifier of the room.
        start_time: The start of the time range.
        end_time: The end of the time range.
    
    Returns:
        List of reservations that overlap with the specified time range.
    
    Raises:
        ValueError: If start_time is not before end_time.
    """
    return self._reservation_repo.find_by_room_and_timerange(
        room_id=room_id,
        start_time=start_time,
        end_time=end_time,
        active_only=True,
    )
```

## File Changes

### Modified Files

| File | Change |
|------|--------|
| `repositories/reservation_repository.py` | Add validation to `find_by_room_and_timerange()` |
| `services/reservation_service.py` | Add `check_room_availability()` and `find_conflicts()` methods |
| `ui/pages/availability.py` | Refactor to use `ReservationService` instead of direct repository |
| `tests/test_repositories/test_reservation_repository.py` | Add tests for validation |

### New Tests Required

1. **Repository validation tests:**
   - `test_find_by_room_and_timerange_rejects_invalid_timerange`
   - `test_find_by_room_and_timerange_accepts_valid_timerange`

2. **Service layer tests:**
   - `test_check_room_availability_returns_true_when_available`
   - `test_check_room_availability_returns_false_when_unavailable`
   - `test_check_room_availability_raises_error_for_invalid_timerange`
   - `test_find_conflicts_returns_overlapping_reservations`

## Error Handling

| Scenario | Repository | Service | UI |
|----------|------------|---------|-----|
| `start_time >= end_time` | Raises `ValueError` | Catches and re-raises as `InvalidReservationError` | Shows error message |
| Room not found | Returns `None` | Raises `RoomNotFoundError` | Catches and shows error |
| Room not active | N/A | Returns `False` | Shows as unavailable |

## Backward Compatibility

- The repository validation change is **breaking** for code that passes invalid time ranges. However:
  - Such code was producing incorrect results anyway
  - The error message is clear and actionable
  - It follows the fail-fast principle

- The service layer addition is **additive** - no existing functionality is removed

- The UI refactoring maintains the same external behavior - the way availability is displayed does not change
