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

- [x] Create models/__init__.py
- [x] Create models/exceptions.py with custom exceptions
- [x] Create models/room.py with Room Pydantic/SQLModel
- [x] Create models/reservation.py with Reservation Pydantic/SQLModel
- [x] Write unit tests for Room model
- [x] Write unit tests for Reservation model

## 3. Repository Layer

- [x] Create repositories/__init__.py
- [x] Create abstract base classes for repositories
- [x] Create repositories/room_repository.py with SQLite implementation
- [x] Create repositories/reservation_repository.py with SQLite implementation
- [x] Write unit tests for RoomRepository (mock-based)
- [x] Write unit tests for ReservationRepository (mock-based)
- [x] Write integration tests with in-memory SQLite

## 4. Service Layer

- [x] Create services/__init__.py
- [x] Create services/room_service.py with CRUD operations
- [x] Create services/reservation_service.py with booking logic
- [x] Implement conflict detection algorithm
- [x] Write unit tests for RoomService
- [x] Write unit tests for ReservationService
- [x] Implement `exclusive_transaction()` context manager in ReservationRepository
- [x] Update `ReservationService.create_reservation()` to use exclusive transaction
- [x] Add retry logic with exponential backoff for "database is locked" errors
- [x] Write unit tests for exclusive transaction behavior
- [x] Write unit tests for database busy error handling

## 5. Database Setup

- [x] Create database initialization module
- [x] Create SQLite database file
- [x] Create table creation scripts
- [x] Add seed data for testing

## 6. UI Layer - Core

- [x] Create ui/__init__.py
- [x] Create ui/pages/__init__.py
- [x] Create main.py with page navigation
- [x] Create UI components directory

## 7. UI - Room Management Page

- [x] Create ui/pages/rooms.py
- [x] Add room list view
- [x] Add room creation form
- [x] Add room edit functionality
- [x] Add room delete functionality

## 8. UI - Reservation Page

- [x] Create ui/pages/reservations.py
- [x] Add reservation list view with filters
- [x] Add reservation creation form
- [x] Add reservation edit functionality
- [x] Add reservation cancellation

## 9. UI - Availability Page

- [x] Create ui/pages/availability.py
- [x] Add availability check form
- [x] Add room list with availability status
- [x] Add capacity and amenity filters

## 10. Testing & Quality

- [x] Run full test suite
- [x] Check code coverage (>80%)
- [x] Run ruff linter and fix issues
- [x] Run mypy type checker and fix issues

## 11. Documentation

- [x] Update README.md with setup instructions
- [x] Document API usage in docstrings
- [x] Create user guide for UI

## 12. Final Verification

- [x] Run Streamlit app and verify all pages work
- [x] Test end-to-end reservation flow
- [x] Validate OpenSpec artifacts
- [x] Archive change proposal

## 13. Concurrency Testing

### 13.1 Test Infrastructure Setup
- [x] Create `tests/test_concurrency/` directory
- [x] Create `tests/test_concurrency/__init__.py`
- [x] Create `tests/test_concurrency/conftest.py` with thread-safe fixtures

### 13.2 Race Condition Tests
- [x] Create `tests/test_concurrency/test_reservation_race_condition.py`
- [x] Test: Multiple concurrent requests for same room/time - only ONE succeeds
- [x] Test: All failed requests receive RoomUnavailableError
- [x] Test: No orphaned/partial reservations after concurrent failures

### 13.3 Exclusive Transaction Tests
- [x] Test: Exclusive transaction blocks concurrent writes
- [x] Test: Transaction is properly released on success
- [x] Test: Transaction is properly released on failure
- [x] Test: Database busy timeout works correctly

### 13.4 Stress Testing
- [x] Test: 10 concurrent reservation attempts - verify single success
- [x] Test: 50 concurrent reservation attempts - verify single success
- [x] Test: Mixed concurrent reads and writes don't corrupt data
