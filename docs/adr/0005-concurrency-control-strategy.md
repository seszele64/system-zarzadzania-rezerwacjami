# Use exclusive transactions for reservation creation

## Status

Proposed

## Context

A recent architectural review identified a critical race condition in the room reservation system:
- Multiple users can simultaneously check availability and both see "available"
- Both can then create reservations for the same room/time slot
- Result: Double-booking

SQLite's default `DEFERRED` transaction isolation doesn't lock on reads, so the check-then-create pattern is vulnerable.

Key constraints:
- Multiple users may attempt to book the same room simultaneously
- SQLite's concurrency model: multiple readers, single writer
- Race condition between availability check (read) and reservation save (write)
- Default DEFERRED transactions don't prevent this race

## Decision

We will use explicit `BEGIN EXCLUSIVE TRANSACTION` for reservation creation. This approach implements pessimistic locking in the ReservationService, where the lock is acquired before the availability check and held until the save completes.

Keep synchronous (not async) operations as they are appropriate for SQLite + Streamlit.

## Implementation Pattern

```python
import sqlite3
from contextlib import contextmanager
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session


class ReservationService:
    """Service for managing reservations with concurrency control."""
    
    def __init__(self, session_factory: callable) -> None:
        self._session_factory = session_factory
    
    @contextmanager
    def _exclusive_transaction(self):
        """Context manager for exclusive database transactions."""
        session = self._session_factory()
        connection = session.connection()
        
        try:
            # Begin exclusive transaction - blocks other writers
            connection.execute("BEGIN EXCLUSIVE")
            yield session
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            session.close()
    
    def create_reservation(
        self,
        room_id: str,
        user_id: str,
        start_time: datetime,
        end_time: datetime,
    ) -> Reservation:
        """Create a new reservation with exclusive transaction."""
        with self._exclusive_transaction() as session:
            # Check availability within the exclusive transaction
            room = session.get(Room, room_id)
            if room is None:
                raise RoomNotFoundError(f"Room '{room_id}' not found")
            
            # Check for conflicting reservations
            conflicts = self._check_conflicts(session, room_id, start_time, end_time)
            if conflicts:
                raise RoomUnavailableError(
                    f"Room is not available from {start_time} to {end_time}"
                )
            
            # Create reservation (still within exclusive lock)
            reservation = Reservation(
                room_id=room_id,
                user_id=user_id,
                start_time=start_time,
                end_time=end_time,
            )
            session.add(reservation)
            session.commit()
            
            return reservation
    
    def _check_conflicts(
        self,
        session: Session,
        room_id: str,
        start_time: datetime,
        end_time: datetime,
    ) -> list[Reservation]:
        """Check for conflicting reservations."""
        return session.exec(
            select(Reservation).where(
                Reservation.room_id == room_id,
                Reservation.start_time < end_time,
                Reservation.end_time > start_time,
            )
        ).all()
```

For SQLModel, configure the engine with proper timeout handling:

```python
from sqlmodel import create_engine, Session

# Create engine with busy timeout
engine = create_engine(
    "sqlite:///reservations.db",
    connect_args={"check_same_thread": False},
)

# Set busy timeout to wait for locks (in milliseconds)
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA busy_timeout = 5000")  # Wait up to 5 seconds
    cursor.close()
```

Handle database locked errors gracefully:

```python
class ReservationService:
    """Service for managing reservations with concurrency control."""
    
    def __init__(
        self,
        session_factory: callable,
        max_retries: int = 3,
        base_delay: float = 0.1,
    ) -> None:
        self._session_factory = session_factory
        self._max_retries = max_retries
        self._base_delay = base_delay
    
    def create_reservation(
        self,
        room_id: str,
        user_id: str,
        start_time: datetime,
        end_time: datetime,
    ) -> Reservation:
        """Create a new reservation with retry logic for lock timeouts."""
        last_exception = None
        
        for attempt in range(self._max_retries):
            try:
                return self._create_reservation_impl(
                    room_id, user_id, start_time, end_time
                )
            except OperationalError as e:
                if "database is locked" in str(e) and attempt < self._max_retries - 1:
                    last_exception = e
                    # Exponential backoff
                    time.sleep(self._base_delay * (2 ** attempt))
                    continue
                raise ReservationError(
                    "Unable to complete reservation. Please try again."
                ) from last_exception
        
        raise ReservationError(
            "Unable to complete reservation after multiple attempts."
        ) from last_exception
```

## Consequences

### Positive

- **Guaranteed prevention of double-bookings**: Exclusive locks ensure only one reservation can be created at a time for a given room/time
- **Simple implementation**: No complex versioning or retry logic needed for the happy path
- **Data integrity**: Transactions ensure atomic check-and-create operations
- **No code changes for read operations**: Availability checks remain unchanged
- **Works with SQLite**: Leverages SQLite's built-in locking mechanism
- **Explicit control**: Transactions are clearly visible in code, making concurrency behavior obvious

### Negative

- **Serial execution**: Reservation creation is serialized, which may cause delays under high load
- **Slightly slower creation**: Lock acquisition adds overhead to every reservation creation
- **Potential lock contention**: Users may experience delays when many try to book simultaneously
- **Database locked errors**: Under extreme load, users may encounter "database is locked" errors (handled with retry logic)
- **Not ideal for high concurrency**: If the system scales significantly, this approach may become a bottleneck
- **Retry complexity**: Requires implementation of retry logic to handle transient lock timeouts

## Alternatives Considered

### Option 1: Async operations

Use async/await patterns with asyncio and async database drivers.

**Why not chosen:**
- Doesn't solve the race condition - async only helps with I/O waiting, not concurrency conflicts
- Adds complexity without addressing the core problem
- SQLite's locking is independent of sync/async mode
- Current Streamlit architecture is synchronous

### Option 2: PostgreSQL with exclusion constraints

Use PostgreSQL with table-level exclusion constraints to prevent overlapping reservations.

**Why not chosen:**
- Too heavy for current scope - adds significant infrastructure requirements
- Requires migration from SQLite
- Overkill for the expected user load
- May be considered for future scaling phase (see ADR-0001)

### Option 3: Redis distributed locking

Implement distributed locking using Redis for cross-process synchronization.

**Why not chosen:**
- Overkill for SQLite-based application
- Adds external dependency (Redis server)
- Increases system complexity and deployment requirements
- Not needed given SQLite's built-in locking

### Option 4: Optimistic locking with version column

Add a version column to reservations and implement optimistic locking with retry logic.

**Why not chosen:**
- Adds complexity to the data model
- Still requires retry logic for conflicts
- Pessimistic locking is simpler for this use case
- Optimistic locking is better when conflicts are rare (not true here during busy periods)

## Related Decisions

- [ADR-0001: Use SQLite as database](0001-use-sqlite-as-database.md) - SQLite's locking model enables this solution
- [ADR-0002: Use SQLModel as ORM](0002-use-sqlmodel-as-orm.md) - SQLModel supports transaction management
- [ADR-0003: Use Repository and Service Layer architecture](0003-use-repository-and-service-layer-architecture.md) - Service layer implements concurrency control

## Notes

- Monitor lock contention in production and adjust `busy_timeout` if needed
- Consider adding a queue system if reservation volume increases significantly
- Document expected load limits for operations using exclusive transactions
- The retry implementation should include proper logging for debugging issues
- Consider adding user feedback when retries are needed (e.g., "Please wait...")

---

*Created: 2024-03-17*
