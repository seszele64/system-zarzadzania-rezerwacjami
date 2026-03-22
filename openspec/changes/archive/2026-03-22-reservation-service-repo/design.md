# Design: reservation-service-repo

## Overview

This change enhances the ReservationService and ReservationRepository to address four critical issues:
1. Business rules validation integration
2. Pagination support for reservation listings
3. Audit trail tracking (created_by/updated_by)
4. Concurrency control alignment with ADR-0005 (SQLite BEGIN EXCLUSIVE)

## Technical Approach

### 1. Business Rules Integration (Issue #2)

**Dependency:** `validation/business_rules_validator.py` (exists from foundation-models)

**File changes:** `services/reservation_service.py`

**Implementation:**

```python
from validation.business_rules_validator import BusinessRulesValidator

class ReservationService:
    def __init__(
        self,
        reservation_repo: ReservationRepository,
        room_repo: RoomRepository,
        validator: BusinessRulesValidator | None = None,
    ) -> None:
        self._reservation_repo = reservation_repo
        self._room_repo = room_repo
        self._validator = validator or BusinessRulesValidator()

    def create_reservation(
        self,
        room_id: str,
        user_id: str,
        start_time: datetime,
        end_time: datetime,
        title: str,
        created_by: str | None = None,
    ) -> Reservation:
        # Validate business rules first
        errors = self._validator.validate(start_time, end_time)
        if errors:
            raise InvalidReservationError("; ".join(errors))
        
        # ... rest of implementation
        if created_by:
            reservation.set_created_by(created_by)
```

**Key points:**
- `BusinessRulesValidator` is injected via constructor (dependency injection pattern)
- Default to new instance if not provided (allows testing with mock)
- `validate()` returns list of error messages - join with "; " for combined error
- Raise `InvalidReservationError` with combined message

---

### 2. Pagination Support (Issue #3)

**Dependency:** `infrastructure/pagination.py` (PaginatedResult exists from foundation-models)

**Files to modify:**
- `repositories/base.py` - Add abstract method definitions
- `repositories/reservation_repository.py` - Implement get_all_paginated() and find_by_user_id_paginated()
- `services/reservation_service.py` - Add service-level paginated methods

**Repository layer changes:**

```python
# repositories/base.py - Add abstract methods to ReservationRepository
@abstractmethod
def get_all_paginated(
    self,
    page: int,
    page_size: int,
    active_only: bool = True,
) -> PaginatedResult[Reservation]:
    pass

@abstractmethod
def find_by_user_id_paginated(
    self,
    user_id: str,
    page: int,
    page_size: int,
    active_only: bool = True,
) -> PaginatedResult[Reservation]:
    pass
```

```python
# repositories/reservation_repository.py - Implement in SQLiteReservationRepository
def get_all_paginated(
    self,
    page: int,
    page_size: int,
    active_only: bool = True,
) -> PaginatedResult[Reservation]:
    """Get all reservations with pagination."""
    all_reservations = self.get_all()
    
    if active_only:
        all_reservations = [r for r in all_reservations if r.status == "confirmed"]
    
    # Explicit ordering by start_time (ascending) for consistent pagination
    all_reservations = sorted(all_reservations, key=lambda r: r.start_time)
    
    total = len(all_reservations)
    start_idx = (page - 1) * page_size
    end_idx = start_idx + page_size
    page_items = all_reservations[start_idx:end_idx]
    
    return PaginatedResult[Reservation](
        items=page_items,
        total=total,
        page=page,
        page_size=page_size,
    )

def find_by_user_id_paginated(
    self,
    user_id: str,
    page: int,
    page_size: int,
    active_only: bool = True,
) -> PaginatedResult[Reservation]:
    """Get user reservations with pagination."""
    all_user_reservations = self.find_by_user_id(user_id, active_only=active_only)
    
    # Explicit ordering by start_time (ascending) for consistent pagination
    all_user_reservations = sorted(all_user_reservations, key=lambda r: r.start_time)
    
    total = len(all_user_reservations)
    start_idx = (page - 1) * page_size
    end_idx = start_idx + page_size
    page_items = all_user_reservations[start_idx:end_idx]
    
    return PaginatedResult[Reservation](
        items=page_items,
        total=total,
        page=page,
        page_size=page_size,
    )
```

**Service layer changes:**

```python
# services/reservation_service.py
def get_all_reservations_paginated(
    self,
    page: int,
    page_size: int,
    active_only: bool = True,
) -> PaginatedResult[Reservation]:
    """Get all reservations with pagination."""
    return self._reservation_repo.get_all_paginated(page, page_size, active_only)

def get_reservations_by_user_paginated(
    self,
    user_id: str,
    page: int,
    page_size: int,
    active_only: bool = True,
) -> PaginatedResult[Reservation]:
    """Get user reservations with pagination."""
    return self._reservation_repo.find_by_user_id_paginated(
        user_id, page, page_size, active_only
    )
```

---

### 3. Audit Trail (Issue #6)

**Dependency:** `models/audit.py` - AuditFields mixin with `created_by`, `updated_by` (exists from foundation-models)

**File changes:** `services/reservation_service.py`

**Implementation:**

```python
def create_reservation(
    self,
    room_id: str,
    user_id: str,
    start_time: datetime,
    end_time: datetime,
    title: str,
    created_by: str | None = None,  # NEW PARAMETER
) -> Reservation:
    # ... validation ...
    
    reservation = Reservation(
        id=str(uuid4()),
        room_id=room_id,
        user_id=user_id,
        title=title,
        start_time=start_time,
        end_time=end_time,
        status="confirmed",
        created_at=datetime.now(),
        updated_at=datetime.now(),
    )
    
    if created_by:
        reservation.set_created_by(created_by)
    
    return self._reservation_repo.save(reservation)

def cancel_reservation(
    self,
    reservation_id: str,
    updated_by: str | None = None,  # NEW PARAMETER
) -> Reservation:
    reservation = self._reservation_repo.get(reservation_id)
    if reservation is None:
        raise ReservationNotFoundError(f"Reservation '{reservation_id}' not found")
    
    reservation.cancel()
    
    if updated_by:
        reservation.set_updated_by(updated_by)
    
    return self._reservation_repo.save(reservation)
```

---

### 4. Concurrency Control Alignment (Issue #14)

**Reference:** ADR-0005 - Use exclusive transactions for reservation creation

**File changes:** `repositories/reservation_repository.py`

**Original design approach:**
- ADR-0005 specified using SQLite `BEGIN EXCLUSIVE` transaction
- Initial implementation plan was to execute raw SQL `BEGIN EXCLUSIVE` on the connection

**Issues encountered with BEGIN EXCLUSIVE approach:**

1. **SQLAlchemy 2.0 Compatibility**: SQLAlchemy 2.0's autobegin feature automatically starts transactions, causing "cannot start a transaction within a transaction" errors when attempting to execute raw `BEGIN EXCLUSIVE` commands.

2. **Connection Pool Conflict**: SQLAlchemy's `StaticPool` (used in testing) shares a single connection across threads, making raw transaction commands problematic.

**New implementation using file-based locking:**

```python
import fcntl
from pathlib import Path
from contextlib import contextmanager
from typing import Generator

class SQLiteReservationRepository(ReservationRepository):
    def __init__(self, session: Session) -> None:
        self._session = session
    
    @contextmanager
    def exclusive_transaction(self) -> Generator[None, None, None]:
        """Context manager for exclusive database access using file-based locking.

        Uses file-based locking to serialize access to the reservation system.
        This ensures thread-safe exclusive access even when using connection pools
        like StaticPool that share a single connection across threads.
        
        Retry logic with exponential backoff is handled at the service layer
        via the @retry_on_locked decorator, not in this method.
        """
        lock_file_path = Path("/tmp/reservation_service_lock.lock")
        lock_file_path.parent.mkdir(parents=True, exist_ok=True)

        lock_file_handle = None
        try:
            lock_file_handle = open(lock_file_path, "w")
            fcntl.flock(lock_file_handle.fileno(), fcntl.LOCK_EX)  # Blocks until acquired
            
            yield
            
            # Commit on success
            self._session.commit()
            
        except Exception:
            # Rollback on any error
            self._session.rollback()
            raise
            
        finally:
            if lock_file_handle:
                fcntl.flock(lock_file_handle.fileno(), fcntl.LOCK_UN)
                lock_file_handle.close()
```

**Key design decisions:**

1. **File-based locking (`fcntl.flock`)**: Works across both threads and processes, unlike `threading.Lock()` which only works within a single process.

2. **Lock file location**: `/tmp/reservation_service_lock.lock` - works on Unix-like systems; for cross-platform, could be enhanced to use Windows equivalents.

3. **Service layer retry logic**: The `@retry_on_locked` decorator in `services/reservation_service.py` handles retries with exponential backoff for database lock errors.

4. **Same interface**: Maintains the context manager interface (`yield` + commit/rollback) for seamless integration with callers.

**Why this approach优于 BEGIN EXCLUSIVE:**

| Factor | BEGIN EXCLUSIVE | fcntl.flock |
|--------|-----------------|-------------|
| SQLAlchemy 2.0 compatible | No (autobegin conflicts) | Yes |
| Cross-process safety | Yes | Yes |
| Connection pool compatible | No | Yes |
| Cross-platform | Yes | Unix only* |
| Implementation complexity | High (raw SQL workarounds) | Low (standard library) |

*Note: For production Windows support, could integrate `msvcrt` locking or use a cross-platform library.

**Key changes from original design:**
1. Replace raw `BEGIN EXCLUSIVE` SQL with file-based locking
2. Remove connection-level transaction management that conflicted with SQLAlchemy
3. Keep retry logic at service layer via `@retry_on_locked` decorator
4. Maintain same context manager interface for callers

---

## Architecture Decisions

| Decision | Rationale |
|----------|-----------|
| Inject BusinessRulesValidator via constructor | Enables dependency injection for testing; defaults to new instance |
| Return combined error messages | User-friendly: see all violations at once instead of one at a time |
| Use list slicing for pagination | Simple, works with existing methods; acceptable for expected data sizes |
| Explicit sorting by start_time for pagination | Ensures consistent ordering; required by specification for paginated results |
| created_by/updated_by as optional parameters | Backward compatible; None means unknown/anonymous |
| Keep exclusive_transaction() context manager interface | Same API for service layer callers; just changes internal implementation |
| Retry logic via @retry_on_locked in service layer | Exponential backoff for lock errors; keeps repository simple and focused on data access |

---

## File Changes Summary

| File | Change Type | Description |
|------|-------------|-------------|
| `services/reservation_service.py` | MODIFY | Add validator integration, audit params, pagination methods |
| `repositories/reservation_repository.py` | MODIFY | Replace threading.Lock with fcntl.flock file-based locking, add pagination methods |
| `repositories/base.py` | MODIFY | Add abstract pagination method definitions |

---

## Testing Considerations

### Unit tests needed:
1. `test_reservation_service.py::test_create_reservation_with_business_rules_validation`
   - Valid reservation passes
   - Invalid advance booking fails
   - Invalid notice period fails
   - Invalid duration fails
   - Outside business hours fails

2. `test_reservation_service.py::test_create_reservation_audit_trail`
   - created_by is set when provided
   - created_by is None when not provided

3. `test_reservation_service.py::test_cancel_reservation_audit_trail`
   - updated_by is set when provided
   - updated_by is None when not provided

4. `test_reservation_service.py::test_pagination_methods`
   - get_all_reservations_paginated returns correct page
   - get_reservations_by_user_paginated filters correctly

5. `test_reservation_repository.py::test_exclusive_transaction_uses_file_locking`
   - Verify file-based locking is used (may require integration test)

6. `test_reservation_repository.py::test_pagination_methods`
   - get_all_paginated returns correct subset
   - find_by_user_id_paginated filters by user

### Integration tests needed:
1. Concurrent booking test to verify file-based locking prevents race conditions
2. Database locked retry test (covered by @retry_on_locked tests)

---

## Dependencies

- `validation/business_rules_validator.py` - Already implemented in foundation-models
- `infrastructure/pagination.py` - PaginatedResult already implemented
- `models/audit.py` - AuditFields mixin already implemented
- `models/reservation.py` - Already inherits AuditFields
- `services/reservation_service.py` - Contains @retry_on_locked decorator for retry logic
