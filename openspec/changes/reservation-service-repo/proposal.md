# Proposal: reservation-service-repo

## Intent

This change addresses critical gaps identified in Issues #2, #3, #6, and #14 that affect the reliability, usability, and correctness of the reservation system. Without these changes, the system cannot enforce business constraints, handle large datasets efficiently, track user actions for accountability, or prevent race conditions in concurrent booking scenarios.

## Scope

**In scope:**
- Integrate BusinessRulesValidator into ReservationService for reservation validation
- Add paginated listing methods (by_room, by_user, get_all) in both repository and service layers
- Add audit trail support (created_by, updated_by) in ReservationService methods
- Replace threading.Lock() with file-based locking using `fcntl.flock()` per ADR-0005

**Out of scope:**
- Changes to Room model or RoomService
- UI modifications
- Authentication/authorization changes beyond audit fields

## Approach

### Business Rules Validation
Integrate `BusinessRulesValidator` into `ReservationService.create_reservation()`. The validator checks 90-day advance booking limit, 1-hour minimum notice, 8-hour maximum duration, 15-minute minimum duration, and business hours (Mon-Fri 8:00-18:00).

### Audit Trail Support
Add optional `created_by` and `updated_by` parameters to `ReservationService.create_reservation()` and `cancel_reservation()`. These flow through to the reservation model audit fields.

### Pagination Support
Add paginated query methods to `ReservationRepository`:
- `get_all_paginated(page, page_size, active_only)`
- `find_by_user_id_paginated(user_id, page, page_size, active_only)`
- `find_by_room_id_paginated(room_id, page, page_size, active_only)`

### Concurrency Control
Replace `threading.Lock()` with `fcntl.flock()` for file-based exclusive locking. The `exclusive_transaction()` context manager acquires an exclusive lock on the database file before performing check-and-save operations.

## Capabilities

### Modified Capabilities

- `reservation`: Add business rules validation (90-day advance, 1-hour notice, 8-hour max, 15-min min, business hours), audit trail tracking (created_by, updated_by), and pagination support to ReservationService

- `infrastructure`: Add file-based exclusive locking via `fcntl.flock()` to ReservationRepository for proper concurrency control per ADR-0005

### New Capabilities

- `services/reservation-service`: ReservationService enhancements including BusinessRulesValidator integration, pagination methods, and audit trail parameters
- `repositories/reservation-repository`: ReservationRepository pagination methods and concurrency control alignment

## Impact

- **Modified Files**: `services/reservation_service.py`, `repositories/reservation_repository.py`, `repositories/base.py`
- **Dependencies**: Issues #2 (Business Rules), #3 (Pagination), #6 (Audit Trail), #14 (Concurrency Control Alignment)
- **Depends On**: foundation-models change (BusinessRulesValidator, PaginatedResult, AuditFields already implemented)
