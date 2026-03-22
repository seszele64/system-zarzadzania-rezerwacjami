# Design: Room Reservation Management System

## Technical Approach

### Architecture Overview

The system follows a three-layer architecture:

```
┌─────────────────────────────────────────────┐
│            UI Layer (Streamlit)             │
│   pages/rooms.py, reservations.py, etc.     │
└─────────────────────┬───────────────────────┘
                      │
┌─────────────────────▼───────────────────────┐
│         Service Layer (Business Logic)      │
│   RoomService, ReservationService           │
└─────────────────────┬───────────────────────┘
                      │
┌─────────────────────▼───────────────────────┐
│       Repository Layer (Data Access)        │
│   RoomRepository, ReservationRepository     │
└─────────────────────┬───────────────────────┘
                      │
┌─────────────────────▼───────────────────────┐
│          Database (SQLite + SQLModel)       │
└─────────────────────────────────────────────┘
```

### Technology Stack

- **Python 3.10+**: Modern type hints with `from __future__ import annotations`
- **Streamlit**: Web UI framework
- **SQLModel**: ORM combining SQLAlchemy and Pydantic v2
- **SQLite**: File-based relational database
- **Pydantic v2**: Data validation and serialization
- **pytest**: Testing framework with fixtures

### Data Models

#### Room Model
```python
from enum import Enum

class RoomStatus(str, Enum):
    """Room availability status."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    MAINTENANCE = "maintenance"

class Room(SQLModel, table=True):
    id: str = Field(primary_key=True)
    name: str = Field(min_length=1, max_length=100)
    capacity: int = Field(gt=0)
    location: str
    amenities: list[str] = Field(default_factory=list)
    status: RoomStatus = Field(default=RoomStatus.ACTIVE)
    version: int = Field(default=1)  # For optimistic locking
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
```

#### Reservation Model
```python
class Reservation(SQLModel, table=True):
    id: str = Field(primary_key=True)
    room_id: str = Field(foreign_key="room.id")
    user_id: str
    title: str
    start_time: datetime
    end_time: datetime
    status: str = Field(default="confirmed")  # confirmed, cancelled
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
```

## Concurrency Control

### Exclusive Transaction Pattern

#### Problem Statement

When multiple users attempt to book the same room simultaneously, a race condition can occur:

1. User A checks availability - room is free
2. User B checks availability - room is also free (before A saves)
3. User A creates reservation - succeeds
4. User B creates reservation - also succeeds (double booking!)

This "check-then-create" pattern without proper locking leads to conflicting reservations.

#### Solution: Pessimistic Locking with Exclusive Transactions

We use SQLite's `BEGIN EXCLUSIVE` transaction mode to acquire a database-level lock before checking availability and creating reservations. This ensures that only one user can perform the check-and-create operation at a time.

#### Repository Layer Changes

Add `exclusive_transaction()` context manager to `ReservationRepository`:

```python
# repositories/reservation_repository.py
from contextlib import contextmanager
from typing import Generator
import sqlite3

class ReservationRepository:
    def __init__(self, session: "Session"):
        self._session = session
    
    @contextmanager
    def exclusive_transaction(self) -> Generator[None, None, None]:
        """Acquire exclusive database lock for transaction.
        
        SQLite: BEGIN EXCLUSIVE locks the database for both reads and writes.
        This prevents any other connection from accessing the database
        until the transaction completes.
        
        Raises:
            sqlite3.OperationalError: If database is locked by another connection
        """
        connection = self._session.get_connection()
        try:
            # Begin exclusive transaction - blocks other writers
            connection.execute("BEGIN EXCLUSIVE")
            try:
                yield
                connection.commit()
            except Exception:
                connection.rollback()
                raise
        except sqlite3.OperationalError as e:
            if "database is locked" in str(e).lower():
                raise RoomReservationError(
                    "The system is busy. Please try again in a few moments."
                ) from e
            raise
```

#### Service Layer Usage

The `ReservationService.create_reservation()` method wraps the check-and-create operations in an exclusive transaction:

```python
# services/reservation_service.py
from datetime import datetime
from uuid import uuid4
from models.reservation import Reservation
from models.exceptions import RoomNotFoundError, RoomUnavailableError, RoomReservationError

class ReservationService:
    def __init__(
        self,
        reservation_repo: ReservationRepository,
        room_repo: RoomRepository,
    ) -> None:
        self._reservation_repo = reservation_repo
        self._room_repo = room_repo
    
    def create_reservation(
        self,
        room_id: str,
        user_id: str,
        start_time: datetime,
        end_time: datetime,
        title: str,
    ) -> Reservation:
        """Create a new reservation with exclusive lock to prevent race conditions.
        
        Uses pessimistic locking to ensure atomic check-and-create operation.
        
        Raises:
            RoomNotFoundError: If the room does not exist
            RoomUnavailableError: If room is already booked for the time
            RoomReservationError: If database lock cannot be acquired
        """
        # Validate room exists
        room = self._room_repo.get(room_id)
        if room is None:
            raise RoomNotFoundError(f"Room '{room_id}' not found")
        
        # Use exclusive transaction to prevent concurrent bookings
        with self._reservation_repo.exclusive_transaction():
            # Check availability WITHIN the lock
            # This ensures no other transaction can create a conflicting reservation
            if not self._is_available(room_id, start_time, end_time):
                raise RoomUnavailableError(
                    f"Room '{room.name}' is not available for the requested time"
                )
            
            # Create reservation while lock is held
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
            
            return self._reservation_repo.save(reservation)
    
    def _is_available(
        self,
        room_id: str,
        start_time: datetime,
        end_time: datetime,
    ) -> bool:
        """Check if room is available for the given time range.
        
        This method is called WITHIN the exclusive transaction.
        """
        # Query for overlapping reservations
        existing = self._reservation_repo.find_by_room_and_timerange(
            room_id=room_id,
            start_time=start_time,
            end_time=end_time,
        )
        return len(existing) == 0
```

#### Error Handling

The system handles database locking errors with user-friendly messages and retry logic:

```python
# Error handling in repository
import time
import random
from functools import wraps

def retry_on_locked(max_retries: int = 3, base_delay: float = 0.1):
    """Decorator to retry operations on database lock errors with exponential backoff."""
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
                        # Exponential backoff with jitter
                        delay = base_delay * (2 ** attempt) + random.uniform(0, 0.1)
                        time.sleep(delay)
                        continue
                    raise
            
            # All retries exhausted
            raise RoomReservationError(
                "Unable to complete the reservation. The system is experiencing "
                "high load. Please try again."
            ) from last_exception
        return wrapper
    return decorator
```

**Error Message Strategy**:

| Error Type | User Message |
|------------|---------------|
| Room not found | "The selected room does not exist." |
| Time unavailable | "The room is not available for the selected time. Please choose different times." |
| Database locked (retry failed) | "The system is busy. Please try again in a few moments." |
| Invalid time range | "Invalid reservation time. End time must be after start time." |

## Architecture Decisions

### Decision: Use UUID for Entity IDs
- **Pros**: No collisions, no need for database sequence, easy distributed generation
- **Cons**: Less human-readable than sequential IDs
- **Verdict**: Use UUID v4 for all entity IDs

### Decision: Soft Delete for Rooms
- **Pros**: Preserves reservation history, allows auditing
- **Cons**: Requires filtering in queries
- **Verdict**: Use `is_active` flag for rooms

### Decision: In-Memory Repositories for Testing
- **Pros**: Fast tests, no database setup, easy mocking
- **Cons**: May not catch SQL-specific issues
- **Verdict**: Use in-memory implementations for unit tests

### Decision: Pydantic Models for API Validation
- **Pros**: Single source of truth, automatic validation
- **Cons**: Need to convert between ORM and Pydantic
- **Verdict**: Use SQLModel which handles both

### Decision: Room Status Enum
- **Pros**: Clear status representation, supports maintenance state, extensible
- **Cons**: Slightly more complex than boolean flag
- **Verdict**: Use RoomStatus enum instead of is_active boolean to support maintenance status

### Decision: Optimistic Locking for Room Updates
- **Pros**: No database-level locking, handles low-contention updates efficiently
- **Cons**: Requires version column, retry logic on conflicts
- **Verdict**: Use version column for optimistic locking on room updates (unlike reservations which use pessimistic locking due to higher contention)

## Data Flow

### Create Reservation Flow
```
1. User fills reservation form (UI)
2. UI calls ReservationService.create_reservation()
3. Service validates:
   - Room exists (via RoomRepository)
   - Time range is valid (start < end, not in past)
   - Room is available (via ReservationRepository)
4. Service creates Reservation object
5. ReservationRepository saves to database
6. Service returns Reservation to UI
7. UI displays success message
```

### Availability Check Flow
```
1. User selects date/time range (UI)
2. UI calls ReservationService.get_available_rooms()
3. Service fetches all active rooms (RoomRepository)
4. Service fetches all reservations for time range (ReservationRepository)
5. Service filters rooms excluding those with conflicts
6. Service returns list of available rooms to UI
7. UI displays available rooms
```

## File Structure

```
system-zarzadzania-rezerwacjami/
├── main.py                      # Streamlit app entry point
├── requirements.txt             # Dependencies
├── pyproject.toml              # Project config
├── models/                      # Domain models
│   ├── __init__.py
│   ├── room.py                 # Room model
│   ├── reservation.py          # Reservation model
│   └── exceptions.py           # Custom exceptions
├── repositories/               # Data access layer
│   ├── __init__.py
│   ├── room_repository.py      # RoomRepository (ABC + SQL implementation)
│   └── reservation_repository.py
├── services/                    # Business logic layer
│   ├── __init__.py
│   ├── room_service.py        # RoomService
│   └── reservation_service.py  # ReservationService
├── ui/                         # Streamlit interface
│   ├── __init__.py
│   ├── pages/
│   │   ├── __init__.py
│   │   ├── rooms.py
│   │   ├── reservations.py
│   │   └── availability.py
│   └── components/
│       ├── __init__.py
│       ├── room_card.py
│       └── reservation_form.py
└── tests/                       # Test suite
    ├── __init__.py
    ├── conftest.py
    ├── test_models/
    ├── test_services/
    └── test_repositories/
```

## Error Handling

Custom exceptions for domain-specific errors:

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
```

## Testing Strategy

1. **Unit Tests**: Test services with mocked repositories
2. **Integration Tests**: Test repositories with in-memory SQLite
3. **UI Tests**: Use Streamlit testing utilities
4. **Coverage Target**: >80% code coverage

## Future Considerations

- User authentication and role-based access
- Recurring reservations
- Calendar integration (Google Calendar, Outlook)
- Email/SMS notifications
- REST API for mobile apps
- Database migration to PostgreSQL for scaling
