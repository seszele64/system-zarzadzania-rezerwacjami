# Tasks

## 1. Project Infrastructure

- [x] Create project directory structure
- [x] Create requirements.txt with dependencies
- [x] Create pyproject.toml for project configuration
- [x] Set up virtual environment with uv
- [x] Install dependencies
- [x] Create .ruff.toml for linting configuration
- [x] Create mypy.ini for type checking configuration

## 2. Domain Models

- [ ] Create models/__init__.py
- [ ] Create models/exceptions.py with custom exceptions
- [ ] Create models/room.py with Room Pydantic/SQLModel
- [ ] Create models/reservation.py with Reservation Pydantic/SQLModel
- [x] Write unit tests for Room model
- [x] Write unit tests for Reservation model

## 3. Repository Layer

- [ ] Create repositories/__init__.py
- [ ] Create abstract base classes for repositories
- [ ] Create repositories/room_repository.py with SQLite implementation
- [ ] Create repositories/reservation_repository.py with SQLite implementation
- [ ] Write unit tests for RoomRepository (mock-based)
- [ ] Write unit tests for ReservationRepository (mock-based)
- [ ] Write integration tests with in-memory SQLite

## 4. Service Layer

- [ ] Create services/__init__.py
- [ ] Create services/room_service.py with CRUD operations
- [ ] Create services/reservation_service.py with booking logic
- [ ] Implement conflict detection algorithm
- [ ] Write unit tests for RoomService
- [ ] Write unit tests for ReservationService
- [ ] Implement `exclusive_transaction()` context manager in ReservationRepository
- [ ] Update `ReservationService.create_reservation()` to use exclusive transaction
- [ ] Add retry logic with exponential backoff for "database is locked" errors
- [ ] Write unit tests for exclusive transaction behavior
- [ ] Write unit tests for database busy error handling

## 5. Database Setup

- [ ] Create database initialization module
- [ ] Create SQLite database file
- [ ] Create table creation scripts
- [ ] Add seed data for testing

## 6. UI Layer - Core

- [ ] Create ui/__init__.py
- [ ] Create ui/pages/__init__.py
- [ ] Create main.py with page navigation
- [ ] Create UI components directory

## 7. UI - Room Management Page

- [ ] Create ui/pages/rooms.py
- [ ] Add room list view
- [ ] Add room creation form
- [ ] Add room edit functionality
- [ ] Add room delete functionality

## 8. UI - Reservation Page

- [ ] Create ui/pages/reservations.py
- [ ] Add reservation list view with filters
- [ ] Add reservation creation form
- [ ] Add reservation edit functionality
- [ ] Add reservation cancellation

## 9. UI - Availability Page

- [ ] Create ui/pages/availability.py
- [ ] Add availability check form
- [ ] Add room list with availability status
- [ ] Add capacity and amenity filters

## 10. Testing & Quality

- [ ] Run full test suite
- [ ] Check code coverage (>80%)
- [ ] Run ruff linter and fix issues
- [ ] Run mypy type checker and fix issues

## 11. Documentation

- [ ] Update README.md with setup instructions
- [ ] Document API usage in docstrings
- [ ] Create user guide for UI

## 12. Final Verification

- [ ] Run Streamlit app and verify all pages work
- [ ] Test end-to-end reservation flow
- [ ] Validate OpenSpec artifacts
- [ ] Archive change proposal

## 13. Concurrency Testing

### 13.1 Test Infrastructure Setup
- [ ] Create `tests/test_concurrency/` directory
- [ ] Create `tests/test_concurrency/__init__.py`
- [ ] Create `tests/test_concurrency/conftest.py` with thread-safe fixtures

### 13.2 Race Condition Tests
- [ ] Create `tests/test_concurrency/test_reservation_race_condition.py`
- [ ] Test: Multiple concurrent requests for same room/time - only ONE succeeds
- [ ] Test: All failed requests receive RoomUnavailableError
- [ ] Test: No orphaned/partial reservations after concurrent failures

### 13.3 Exclusive Transaction Tests
- [ ] Test: Exclusive transaction blocks concurrent writes
- [ ] Test: Transaction is properly released on success
- [ ] Test: Transaction is properly released on failure
- [ ] Test: Database busy timeout works correctly

### 13.4 Stress Testing
- [ ] Test: 10 concurrent reservation attempts - verify single success
- [ ] Test: 50 concurrent reservation attempts - verify single success
- [ ] Test: Mixed concurrent reads and writes don't corrupt data
