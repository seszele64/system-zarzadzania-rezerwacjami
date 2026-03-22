# Tasks: reservation-service-repo

## Phase 1: Repository Layer Changes

### 1.1 Update ReservationRepository base class
- [x] Add abstract method `get_all_paginated()` to `repositories/base.py`
- [x] Add abstract method `find_by_user_id_paginated()` to `repositories/base.py`

### 1.2 Implement pagination in SQLiteReservationRepository
- [x] Implement `get_all_paginated()` method in `repositories/reservation_repository.py`
- [x] Implement `find_by_user_id_paginated()` method in `repositories/reservation_repository.py`

### 1.3 Implement BEGIN EXCLUSIVE concurrency control
- [x] Remove `_reservation_lock = threading.Lock()` from `repositories/reservation_repository.py`
- [x] Modify `exclusive_transaction()` to use SQLite `BEGIN EXCLUSIVE` instead of threading.Lock
- [x] Update `exclusive_transaction()` to execute on raw connection
- [x] Keep retry logic for "database is locked" errors
- [x] Ensure backward compatibility of the context manager interface

---

## Phase 2: Service Layer Changes

### 2.1 Integrate BusinessRulesValidator
- [x] Add `BusinessRulesValidator` import to `services/reservation_service.py`
- [x] Add `validator` parameter to `ReservationService.__init__()`
- [x] Call `self._validator.validate()` in `create_reservation()` before availability check
- [x] Raise `InvalidReservationError` with combined error messages on validation failure

### 2.2 Add audit trail parameters
- [x] Add `created_by: str | None = None` parameter to `create_reservation()`
- [x] Call `reservation.set_created_by()` when created_by is provided
- [x] Add `updated_by: str | None = None` parameter to `cancel_reservation()`
- [x] Call `reservation.set_updated_by()` when updated_by is provided

### 2.3 Add pagination methods
- [x] Add `get_all_reservations_paginated()` method to `ReservationService`
- [x] Add `get_reservations_by_user_paginated()` method to `ReservationService`

---

## Phase 3: Testing

### 3.1 Unit tests for BusinessRulesValidator integration
- [x] Add test: valid reservation passes validation
- [x] Add test: exceeds 90-day advance booking limit fails
- [x] Add test: less than 1-hour notice fails
- [x] Add test: exceeds 8-hour maximum duration fails
- [x] Add test: less than 15-minute minimum duration fails
- [x] Add test: outside business hours fails
- [x] Add test: combined error messages returned

### 3.2 Unit tests for audit trail
- [x] Add test: create_reservation sets created_by when provided
- [x] Add test: create_reservation leaves created_by None when not provided
- [x] Add test: cancel_reservation sets updated_by when provided
- [x] Add test: cancel_reservation leaves updated_by None when not provided

### 3.3 Unit tests for pagination
- [x] Add test: get_all_reservations_paginated returns correct page
- [x] Add test: get_all_reservations_paginated returns correct total
- [x] Add test: get_all_reservations_paginated filters by active_only
- [x] Add test: get_reservations_by_user_paginated filters by user
- [x] Add test: get_reservations_by_user_paginated returns empty for user with no reservations
- [x] Add test: pagination page_size validation (page >= 1, page_size >= 1)

### 3.4 Unit tests for BEGIN EXCLUSIVE
- [x] Add test: exclusive_transaction acquires database lock
- [x] Add test: concurrent transactions are serialized
- [x] Add test: database locked error triggers retry

### 3.5 Repository pagination tests
- [x] Add test: get_all_paginated returns correct subset
- [x] Add test: find_by_user_id_paginated filters by user correctly
- [x] Add test: pagination maintains ordering by start_time

### 3.6 Integration tests
- [x] Add integration test: concurrent booking with multiple threads
- [x] Add integration test: database locked retry mechanism works

---

## Phase 4: Verification

### 4.1 Code quality checks
- [x] Run ruff linting on modified files
- [x] Run mypy type checking on modified files
- [x] Ensure all type hints are present

### 4.2 Test execution
- [x] Run pytest on test_reservation_service.py
- [x] Run pytest on test_reservation_repository.py
- [x] Run pytest with coverage report (--cov=. --cov-report=term)

### 4.3 Integration verification
- [x] Run full test suite to ensure no regressions
- Note: Concurrent booking and database locked retry tests implemented in Phase 3 (section 3.6)

---

## Phase 5: Documentation

### 5.1 Update docstrings
- [x] Update `create_reservation()` docstring with new parameters
- [x] Update `cancel_reservation()` docstring with new parameters
- [x] Add docstring for new pagination methods

### 5.2 Update README if needed
- [x] Document new business rules validation
- [x] Document new pagination parameters

---

## Dependencies

- `validation/business_rules_validator.py` - Exists from foundation-models
- `infrastructure/pagination.py` - PaginatedResult exists from foundation-models
- `models/audit.py` - AuditFields mixin exists from foundation-models
- `docs/adr/0005-concurrency-control-strategy.md` - ADR specifying BEGIN EXCLUSIVE

## Files to Modify

| File | Changes |
|------|---------|
| `repositories/base.py` | Add 2 abstract pagination methods |
| `repositories/reservation_repository.py` | Remove threading.Lock, implement BEGIN EXCLUSIVE, add pagination methods |
| `services/reservation_service.py` | Add validator, audit params, pagination methods |
| `tests/test_services/test_reservation_service.py` | Add tests for new functionality |
| `tests/test_repositories/test_reservation_repository.py` | Add pagination tests |

## Estimated Requirements

- BusinessRulesValidator integration: 1 method change, 1 new call
- Audit trail: 2 parameter additions
- Pagination: 4 new methods (2 repo, 2 service)
- Concurrency: 1 method rewrite
