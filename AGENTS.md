# AGENTS.md - Room Reservation Management System

## Project Overview

This is a Python-based room reservation management system (system zarządzania rezerwacjami sal). The project enables users to manage meeting rooms, create reservations, and check room availability through a Streamlit-based web interface.

**Key Features:**
- Room management (add, update, delete rooms)
- Reservation creation and management
- Availability checking
- Streamlit UI for user interaction

**Technical Stack:**
- Python 3.10+
- Streamlit for web interface
- Pydantic for data validation
- pytest for testing

> **Note:** This project uses [`uv`](https://github.com/astral-sh/uv) as the package manager - a fast Python package installer and resolver written in Rust. All package management commands below use `uv` instead of `pip`.

---

## 1. Build/Test/Lint Commands

### Python Project Setup

```bash
# Create virtual environment
uv venv

# Activate virtual environment
source .venv/bin/activate  # Linux/macOS
.venv\Scripts\activate     # Windows

# Install dependencies from requirements.txt
uv pip install -r requirements.txt

# Sync dependencies (if using pyproject.toml)
uv pip sync

# Add a package
uv pip install <package>
```

### Running Tests

```bash
# Run all tests with coverage report
pytest --cov=. --cov-report=html --cov-report=term

# Run all tests verbosely
pytest -v

# Run specific test file
pytest tests/test_models/test_room.py -v

# Run single test function
pytest tests/test_models/test_room.py::test_room_creation -v

# Run tests matching a pattern
pytest -k "test_room"

# Run with detailed output on failures
pytest -v --tb=long

# Stop on first failure
pytest -x

# Run tests in parallel (if pytest-xdist installed)
pytest -n auto
```

### Linting with Ruff

```bash
# Check linting issues (read-only)
ruff check .

# Auto-fix issues where possible
ruff check . --fix

# Check specific file
ruff check models/room.py

# Show line numbers
ruff check . --show-source

# Use ruff format for formatting (alternative to black)
ruff format .
```

### Type Checking with MyPy

```bash
# Run type checker on all Python files
mypy .

# Run with verbose output
mypy . -v

# Check specific file
mypy models/room.py

# Show error context
mypy . --show-error-context

# Strict mode (recommended for new projects)
mypy . --strict
```

### Running Streamlit App

```bash
# Run the main Streamlit application
streamlit run main.py

# Run with custom port
streamlit run main.py --server.port 8502

# Run in headless mode (for CI/CD)
streamlit run main.py --server.headless true

# Enable debug mode
streamlit run main.py --debug
```

---

## 2. Code Style Guidelines

### Python Version
- **Minimum**: Python 3.10
- Use type hints available in 3.10+ (notably `from __future__ import annotations`)

### Import Style (isort Style)

Organize imports in the following order with blank lines between groups:

```python
# Standard library imports
from datetime import datetime, date
from typing import Optional

# Third-party imports
import streamlit as st
from pydantic import BaseModel, Field

# Local application imports
from models.room import Room
from models.reservation import Reservation
from services.reservation_service import ReservationService
```

### Formatting

- **Line length**: 88 characters (Black default) or 100 characters
- **Indentation**: 4 spaces (no tabs)
- **Trailing commas**: Use where appropriate for better diffs
- **Quote style**: Double quotes for strings, single quotes only when string contains double quotes

```python
# Good
some_very_long_function_name(
    argument_one="value_one",
    argument_two="value_two",
)

# Bad
some_very_long_function_name(argument_one="value_one", argument_two="value_two")
```

### Type Hints (Required)

All function signatures must include type hints:

```python
# Good
def create_reservation(
    room_id: str,
    user_id: str,
    start_time: datetime,
    end_time: datetime,
) -> Reservation:
    """Create a new reservation."""
    ...

# Bad (no type hints)
def create_reservation(room_id, user_id, start_time, end_time):
    ...
```

Use `Optional` for nullable types or the modern `X | None` syntax:

```python
# Modern style (Python 3.10+)
def get_room(room_id: str) -> Room | None:
    ...

# Alternative (still acceptable)
def get_room(room_id: str) -> Optional[Room]:
    ...
```

### Naming Conventions (PEP 8)

| Element | Convention | Example |
|---------|------------|---------|
| Functions/variables | snake_case | `get_available_rooms`, `reservation_list` |
| Classes | PascalCase | `Room`, `ReservationService` |
| Constants | UPPER_CASE | `MAX_ROOM_CAPACITY`, `DEFAULT_TIMEOUT` |
| Private methods | snake_case with prefix | `_calculate_availability` |
| Package/module | short, lowercase | `models`, `services` |

### Error Handling

Use custom exceptions with explicit error messages:

```python
class ReservationError(Exception):
    """Base exception for reservation-related errors."""
    pass


class RoomNotFoundError(ReservationError):
    """Raised when a room is not found."""
    pass


class InvalidReservationError(ReservationError):
    """Raised when reservation data is invalid."""
    pass


class RoomUnavailableError(ReservationError):
    """Raised when room is not available for booking."""
    pass


# Usage example
def book_room(room_id: str, start: datetime, end: datetime) -> Reservation:
    room = room_repository.get(room_id)
    if room is None:
        raise RoomNotFoundError(f"Room with ID '{room_id}' not found")
    
    if not is_available(room_id, start, end):
        raise RoomUnavailableError(
            f"Room '{room.name}' is not available from {start} to {end}"
        )
    
    # ... create reservation
```

### OOP Patterns

#### Domain Models
Define core entities with Pydantic for validation:

```python
from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional


class Room(BaseModel):
    """Domain model for a meeting room."""
    
    id: str = Field(..., description="Unique room identifier")
    name: str = Field(..., min_length=1, max_length=100)
    capacity: int = Field(..., gt=0, description="Maximum room capacity")
    location: str
    amenities: list[str] = Field(default_factory=list)
    is_active: bool = True
    
    class Config:
        """Pydantic configuration."""
        str_strip_whitespace = True
```

#### Repository Pattern
Abstract data access:

```python
from abc import ABC, abstractmethod
from typing import Optional


class RoomRepository(ABC):
    """Abstract repository for room data access."""
    
    @abstractmethod
    def get(self, room_id: str) -> Optional[Room]:
        """Retrieve a room by ID."""
        pass
    
    @abstractmethod
    def get_all(self) -> list[Room]:
        """Retrieve all active rooms."""
        pass
    
    @abstractmethod
    def save(self, room: Room) -> Room:
        """Save or update a room."""
        pass
    
    @abstractmethod
    def delete(self, room_id: str) -> bool:
        """Delete a room by ID."""
        pass
```

#### Service Layer
Business logic in services:

```python
from functools import wraps
import random
import time
import sqlite3


def retry_on_locked(max_retries: int = 3, base_delay: float = 0.1):
    """Decorator to retry operations on database lock errors with exponential backoff.

    This decorator catches SQLite "database is locked" errors and retries the
    operation with exponentially increasing delays plus random jitter.

    Args:
        max_retries: Maximum number of retry attempts. Defaults to 3.
        base_delay: Base delay in seconds for exponential backoff. Defaults to 0.1.

    Returns:
        A decorator that wraps the function with retry logic.
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except sqlite3.OperationalError as e:
                    if "database is locked" in str(e).lower():
                        last_exception = e
                        delay = base_delay * (2**attempt) + random.uniform(0, 0.1)
                        time.sleep(delay)
                        continue
                    raise
            raise RoomReservationError("Unable to complete the reservation.")
        return wrapper
    return decorator


class ReservationService:
    """Service for managing reservation business logic."""

    def __init__(
        self,
        reservation_repo: ReservationRepository,
        room_repo: RoomRepository,
        validator: BusinessRulesValidator | None = None,
    ) -> None:
        """Initialize the reservation service with repositories.

        Args:
            reservation_repo: The repository for reservation data access.
            room_repo: The repository for room data access.
            validator: Optional business rules validator. Defaults to new instance.
        """
        self._reservation_repo = reservation_repo
        self._room_repo = room_repo
        self._validator = validator or BusinessRulesValidator()

    @retry_on_locked(max_retries=3, base_delay=0.1)
    def create_reservation(
        self,
        room_id: str,
        user_id: str,
        start_time: datetime,
        end_time: datetime,
        title: str,
        created_by: str | None = None,
    ) -> Reservation:
        """Create a new reservation with exclusive lock to prevent race conditions.

        Args:
            room_id: The unique identifier of the room to reserve.
            user_id: The unique identifier of the user making the reservation.
            start_time: When the reservation begins.
            end_time: When the reservation ends.
            title: Title or purpose of the reservation.
            created_by: Optional user ID of who is creating the reservation.

        Returns:
            The newly created reservation.

        Raises:
            RoomNotFoundError: If the room does not exist.
            RoomUnavailableError: If room is already booked for the time.
            InvalidReservationError: If business rules are violated.
        """
        # Validate business rules
        errors = self._validator.validate(start_time, end_time)
        if errors:
            raise InvalidReservationError("; ".join(errors))

        # Use exclusive transaction for atomic check-and-create
        with self._reservation_repo.exclusive_transaction():
            if not self._is_available(room_id, start_time, end_time):
                raise RoomUnavailableError(...)

            reservation = Reservation(
                room_id=room_id,
                user_id=user_id,
                title=title,
                start_time=start_time,
                end_time=end_time,
                status="confirmed",
            )
            if created_by:
                reservation.set_created_by(created_by)

            return self._reservation_repo.save(reservation)

    def cancel_reservation(
        self,
        reservation_id: str,
        updated_by: str | None = None,
    ) -> Reservation:
        """Cancel a reservation.

        Args:
            reservation_id: The unique identifier of the reservation to cancel.
            updated_by: Optional user ID of who is cancelling the reservation.

        Returns:
            The cancelled reservation.
        """
        reservation = self._reservation_repo.get(reservation_id)
        if reservation is None:
            raise ReservationNotFoundError(f"Reservation '{reservation_id}' not found")

        reservation.cancel()
        if updated_by:
            reservation.set_updated_by(updated_by)

        return self._reservation_repo.save(reservation)

    def get_all_reservations_paginated(
        self,
        page: int,
        page_size: int,
        active_only: bool = True,
    ) -> PaginatedResult[Reservation]:
        """Get all reservations with pagination.

        Args:
            page: Page number (1-indexed).
            page_size: Number of items per page.
            active_only: If True, only return confirmed reservations.

        Returns:
            Paginated result containing reservations.
        """
        return self._reservation_repo.get_all_paginated(page, page_size, active_only)
```

### Docstrings (Google Style)

```python
def calculate_room_availability(
    room_id: str,
    date: date,
) -> dict[str, list[datetime]]:
    """Calculate available time slots for a room on a specific date.
    
    Args:
        room_id: The unique identifier of the room.
        date: The date to check availability for.
    
    Returns:
        A dictionary with 'available' and 'booked' keys, each containing
        a list of datetime objects representing time slots.
    
    Raises:
        RoomNotFoundError: If the room does not exist.
    
    Example:
        >>> availability = calculate_room_availability("room-001", date(2024, 1, 15))
        >>> print(availability['available'])
        [datetime.datetime(2024, 1, 15, 9, 0), ...]
    """
```

---

## 3. Project Structure

```
system-zarzadzania-rezerwacjami/
├── main.py                      # Application entry point
├── requirements.txt             # Project dependencies
├── pyproject.toml               # Project configuration
├── .ruff.toml                   # Ruff linter configuration
├── mypy.ini                     # MyPy configuration
├── AGENTS.md                    # This file
│
├── models/                      # Domain models
│   ├── __init__.py
│   ├── room.py                 # Room model
│   ├── reservation.py          # Reservation model
│   ├── user.py                # User model
│   ├── role.py                # Role model
│   ├── audit.py               # Audit fields mixin
│   └── exceptions.py          # Custom exceptions
│
├── repositories/               # Data access layer
│   ├── __init__.py
│   ├── base.py                # Abstract base classes
│   ├── room_repository.py      # Room data access
│   └── reservation_repository.py
│
├── services/                    # Business logic layer
│   ├── __init__.py
│   ├── room_service.py         # Room management
│   └── reservation_service.py  # Reservation management
│
├── validation/                  # Business rules validation
│   ├── __init__.py
│   └── business_rules_validator.py  # Reservation validation rules
│
├── infrastructure/              # Shared infrastructure
│   ├── __init__.py
│   └── pagination.py           # PaginatedResult type
│
├── ui/                          # Streamlit interface
│   ├── __init__.py
│   ├── pages/
│   │   ├── __init__.py
│   │   ├── rooms.py            # Room management page
│   │   ├── reservations.py     # Reservation page
│   │   └── availability.py     # Availability check page
│   └── components/
│       ├── __init__.py
│       ├── room_card.py        # Reusable room components
│       └── reservation_form.py
│
└── tests/                       # Test suite
    ├── __init__.py
    ├── conftest.py             # Shared fixtures
    │
    ├── test_models/
    │   ├── __init__.py
    │   ├── test_room.py
    │   ├── test_reservation.py
    │   ├── test_user.py
    │   └── test_audit.py
    │
    ├── test_services/
    │   ├── __init__.py
    │   ├── test_room_service.py
    │   └── test_reservation_service.py
    │
    ├── test_repositories/
    │   ├── __init__.py
    │   ├── test_room_repository.py
    │   ├── test_reservation_repository.py
    │   └── test_integration.py
    │
    ├── test_validation/
    │   └── test_business_rules_validator.py
    │
    ├── test_infrastructure/
    │   └── test_pagination.py
    │
    └── test_concurrency/
        ├── __init__.py
        ├── conftest.py
        ├── test_exclusive_transaction.py
        ├── test_reservation_race_condition.py
        └── test_stress.py
```

### Main Entry Point (main.py)

```python
"""Main application entry point."""
import streamlit as st

from ui.pages import rooms, reservations, availability


def main() -> None:
    """Main application function."""
    st.set_page_config(
        page_title="Room Reservation System",
        page_icon="🏢",
        layout="wide",
    )
    
    st.title("🏢 Room Reservation Management System")
    
    # Navigation
    page = st.sidebar.radio(
        "Navigate",
        ["Rooms", "Reservations", "Check Availability"],
    )
    
    if page == "Rooms":
        rooms.render()
    elif page == "Reservations":
        reservations.render()
    elif page == "Check Availability":
        availability.render()


if __name__ == "__main__":
    main()
```

---

## 4. Testing Guidelines

### pytest with Fixtures

Define shared fixtures in `tests/conftest.py`:

```python
import pytest
from datetime import datetime, date
from models.room import Room
from models.reservation import Reservation


@pytest.fixture
def sample_room() -> Room:
    """Create a sample room for testing."""
    return Room(
        id="room-001",
        name="Conference Room A",
        capacity=10,
        location="Floor 1",
        amenities=["projector", "whiteboard"],
    )


@pytest.fixture
def sample_reservation(sample_room: Room) -> Reservation:
    """Create a sample reservation for testing."""
    return Reservation(
        id="res-001",
        room_id=sample_room.id,
        user_id="user-001",
        start_time=datetime(2024, 1, 15, 9, 0),
        end_time=datetime(2024, 1, 15, 10, 0),
    )


@pytest.fixture
def in_memory_room_repository():
    """Create an in-memory room repository for testing."""
    return InMemoryRoomRepository()
```

### Test Structure

```python
# tests/test_models/test_room.py
import pytest
from pydantic import ValidationError
from models.room import Room


class TestRoom:
    """Test suite for Room model."""
    
    def test_room_creation(self, sample_room: Room) -> None:
        """Test successful room creation."""
        assert sample_room.id == "room-001"
        assert sample_room.name == "Conference Room A"
        assert sample_room.capacity == 10
        assert sample_room.is_active is True
    
    def test_room_validation_fails_for_invalid_capacity(self) -> None:
        """Test that room creation fails with invalid capacity."""
        with pytest.raises(ValidationError) as exc_info:
            Room(
                id="room-002",
                name="Test Room",
                capacity=0,  # Invalid: must be > 0
                location="Floor 1",
            )
        
        assert "greater than 0" in str(exc_info.value)
    
    def test_room_name_trimming(self) -> None:
        """Test that room name whitespace is trimmed."""
        room = Room(
            id="room-003",
            name="  Trimmed Name  ",
            capacity=5,
            location="Floor 2",
        )
        assert room.name == "Trimmed Name"
```

### Coverage Reporting

```bash
# Generate HTML coverage report
pytest --cov=. --cov-report=html

# Generate terminal report with missing lines
pytest --cov=. --cov-report=term-missing

# Minimum coverage threshold (add to pyproject.toml)
[tool.pytest.ini_options]
addopts = "--cov=. --cov-report=term-missing --cov-fail-under=80"

# View HTML report (open in browser)
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
```

---

## 5. Dependencies

### Required Dependencies

```
# requirements.txt

# Web Framework
streamlit>=1.28.0

# Data Validation
pydantic>=2.0.0

# Testing
pytest>=7.4.0
pytest-cov>=4.1.0
pytest-asyncio>=0.21.0

# Type Checking
mypy>=1.5.0

# Linting & Formatting
ruff>=0.1.0

# Date/Time handling (if needed)
python-dateutil>=2.8.0
```

### Optional Dependencies

```
# For in-memory database during testing
aiosqlite>=0.19.0

# For generating test data
faker>=19.0.0

# For async operations (if needed)
httpx>=0.25.0
```

### Development Tools Setup

```bash
# Install all dependencies
uv pip install -r requirements.txt

# Install development dependencies
uv pip install -r requirements-dev.txt

# Verify installation
python -c "import streamlit; import pydantic; import pytest; print('All OK')"
```

---

## Quick Reference

| Task | Command |
|------|---------|
| Install dependencies | `uv pip install -r requirements.txt` |
| Add a package | `uv pip install <package>` |
| Run app | `streamlit run main.py` |
| Run tests | `pytest -v` |
| Run single test | `pytest path/to/test.py::test_name -v` |
| Type check | `mypy .` |
| Lint | `ruff check .` |
| Format | `ruff format .` |
| Coverage | `pytest --cov=. --cov-report=term` |

---

## Working with This Project

1. **Before writing code**: Understand the domain models in `models/`
2. **Adding new features**: Follow the service layer pattern
3. **Writing tests**: Use fixtures from `conftest.py`
4. **Code quality**: Run linters and type checkers before committing
5. **UI changes**: Modify pages in `ui/pages/`

For questions or clarifications, refer to the docstrings in each module.
