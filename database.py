"""Database initialization module for the Room Reservation Management System.

This module provides database connection management, table creation,
and seed data functionality for the SQLite database.

Functions:
    get_engine: Create and return a SQLAlchemy engine instance.
    init_db: Initialize the database and create all tables.
    get_session: Get a database session for database operations.
    seed_data: Add sample data to the database for testing.

Example:
    >>> from database import init_db, seed_data
    >>> init_db()  # Create all tables
    >>> seed_data()  # Add sample data
"""

from __future__ import annotations

import os
from collections.abc import Generator
from contextlib import contextmanager
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from sqlalchemy import event
from sqlmodel import Session, SQLModel, create_engine

from models import Reservation, Room, RoomStatus

if TYPE_CHECKING:
    from sqlalchemy.engine import Engine


# Configurable database path with environment variable override
DEFAULT_DATABASE_PATH = "reservation_system.db"
DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    f"sqlite:///{DEFAULT_DATABASE_PATH}",
)

# Global engine instance (initialized lazily)
_engine: Engine | None = None


def _set_sqlite_pragma(dbapi_conn: Any, connection_record: Any) -> None:
    """Enable foreign key support for SQLite connections.

    This function is registered as an event listener for all SQLite
    connections to ensure foreign key constraints are enforced.
    """
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def get_engine(database_url: str | None = None) -> Engine:
    """Create and return a SQLAlchemy engine instance.

    This function creates a SQLite engine with appropriate configuration
    for foreign key support. The engine is cached for reuse.

    Args:
        database_url: Optional database URL. Defaults to DATABASE_URL.

    Returns:
        Configured SQLAlchemy engine instance.

    Example:
        >>> engine = get_engine()
        >>> print(engine.url)
        sqlite:///reservation_system.db
    """
    global _engine

    if _engine is None:
        url = database_url or DATABASE_URL
        _engine = create_engine(
            url,
            echo=False,
            connect_args={
                "check_same_thread": False,
            },
        )
        # Register foreign key enforcement for all connections
        event.listens_for(_engine, "connect")(_set_sqlite_pragma)

    return _engine


def init_db(database_url: str | None = None) -> None:
    """Initialize the database and create all tables.

    This function creates all tables defined in SQLModel metadata,
    including Room and Reservation tables with proper foreign key
    constraints.

    Args:
        database_url: Optional database URL. Defaults to DATABASE_URL.

    Example:
        >>> init_db()  # Create all tables in the default database
        >>> init_db("sqlite:///test.db")  # Create tables in test database
    """
    engine = get_engine(database_url)
    SQLModel.metadata.create_all(engine)


@contextmanager
def get_session(
    database_url: str | None = None,
) -> Generator[Session, None, None]:
    """Get a database session as a context manager.

    This context manager provides a database session that is automatically
    committed on success or rolled back on exception.

    Args:
        database_url: Optional database URL. Defaults to DATABASE_URL.

    Yields:
        SQLModel Session instance.

    Example:
        >>> with get_session() as session:
        ...     room = Room(
        ...         id="room-001",
        ...         name="Test Room",
        ...         capacity=10,
        ...         location="Floor 1",
        ...     )
        ...     session.add(room)
        ... # Session is automatically committed here
    """
    engine = get_engine(database_url)
    session = Session(engine)

    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def seed_data(database_url: str | None = None) -> None:
    """Add sample data to the database for testing.

    This function creates sample rooms with different capacities and
    amenities, along with sample reservations for testing purposes.

    The function is idempotent - it uses merge (upsert) operations that
    will insert new records or update existing ones, preventing
    UNIQUE constraint violations when called multiple times.

    Args:
        database_url: Optional database URL. Defaults to DATABASE_URL.

    Example:
        >>> seed_data()  # Add sample data to the default database
        >>> seed_data()  # Safe to call multiple times - will update existing
        >>> seed_data("sqlite:///test.db")  # Add data to test database
    """
    # Sample rooms with various capacities and amenities
    sample_rooms = [
        Room(
            id="room-001",
            name="Conference Room A",
            capacity=20,
            location="Floor 1, East Wing",
            amenities=["projector", "whiteboard", "video_conference"],
            status=RoomStatus.ACTIVE,
        ),
        Room(
            id="room-002",
            name="Meeting Room B",
            capacity=10,
            location="Floor 1, West Wing",
            amenities=["whiteboard", "tv_screen"],
            status=RoomStatus.ACTIVE,
        ),
        Room(
            id="room-003",
            name="Small Interview Room",
            capacity=4,
            location="Floor 2, North Wing",
            amenities=["phone"],
            status=RoomStatus.ACTIVE,
        ),
        Room(
            id="room-004",
            name="Board Room",
            capacity=30,
            location="Floor 3, Executive Suite",
            amenities=[
                "projector",
                "whiteboard",
                "video_conference",
                "teleconference",
                "catering",
            ],
            status=RoomStatus.ACTIVE,
        ),
        Room(
            id="room-005",
            name="Training Room",
            capacity=50,
            location="Floor 2, South Wing",
            amenities=[
                "projector",
                "whiteboard",
                "computers",
                "printer",
            ],
            status=RoomStatus.ACTIVE,
        ),
        Room(
            id="room-006",
            name="Breakout Space",
            capacity=8,
            location="Floor 1, Central",
            amenities=["coffee_machine", "whiteboard"],
            status=RoomStatus.ACTIVE,
        ),
        Room(
            id="room-007",
            name="Focus Room",
            capacity=2,
            location="Floor 2, Quiet Zone",
            amenities=["phone", "monitor"],
            status=RoomStatus.ACTIVE,
        ),
        Room(
            id="room-008",
            name="Maintenance Room",
            capacity=10,
            location="Floor 1, Maintenance Area",
            amenities=["whiteboard"],
            status=RoomStatus.MAINTENANCE,
        ),
        Room(
            id="room-009",
            name="Inactive Room",
            capacity=6,
            location="Floor 3, Storage Area",
            amenities=[],
            status=RoomStatus.INACTIVE,
        ),
    ]

    with get_session(database_url) as session:
        # Merge (upsert) all rooms - insert new or update existing
        for room in sample_rooms:
            session.merge(room)

    # Sample reservations (relative to current time for realistic testing)
    now = datetime.now()
    today = now.replace(hour=9, minute=0, second=0, microsecond=0)

    sample_reservations = [
        # Today's reservations
        Reservation(
            id="res-001",
            room_id="room-001",
            user_id="user-001",
            title="Team Standup",
            start_time=today + timedelta(hours=1),
            end_time=today + timedelta(hours=2),
            status="confirmed",
        ),
        Reservation(
            id="res-002",
            room_id="room-002",
            user_id="user-002",
            title="Project Planning",
            start_time=today + timedelta(hours=2, minutes=30),
            end_time=today + timedelta(hours=4),
            status="confirmed",
        ),
        Reservation(
            id="res-003",
            room_id="room-004",
            user_id="user-003",
            title="Executive Meeting",
            start_time=today + timedelta(hours=3),
            end_time=today + timedelta(hours=5),
            status="confirmed",
        ),
        # Tomorrow's reservations
        Reservation(
            id="res-004",
            room_id="room-001",
            user_id="user-004",
            title="Client Presentation",
            start_time=today + timedelta(days=1, hours=2),
            end_time=today + timedelta(days=1, hours=3, minutes=30),
            status="confirmed",
        ),
        Reservation(
            id="res-005",
            room_id="room-003",
            user_id="user-005",
            title="Interview - Developer",
            start_time=today + timedelta(days=1, hours=1),
            end_time=today + timedelta(days=1, hours=2),
            status="confirmed",
        ),
        # This week's reservations
        Reservation(
            id="res-006",
            room_id="room-005",
            user_id="user-006",
            title="Training Session - New Hires",
            start_time=today + timedelta(days=2, hours=1),
            end_time=today + timedelta(days=2, hours=5),
            status="confirmed",
        ),
        Reservation(
            id="res-007",
            room_id="room-006",
            user_id="user-007",
            title="Brainstorming Session",
            start_time=today + timedelta(days=3, hours=2),
            end_time=today + timedelta(days=3, hours=3),
            status="confirmed",
        ),
        # Cancelled reservation (for testing)
        Reservation(
            id="res-008",
            room_id="room-002",
            user_id="user-008",
            title="Cancelled Meeting",
            start_time=today + timedelta(hours=5),
            end_time=today + timedelta(hours=6),
            status="cancelled",
        ),
        # More reservations for room-001 (to test availability)
        Reservation(
            id="res-009",
            room_id="room-001",
            user_id="user-009",
            title="Afternoon Sync",
            start_time=today + timedelta(hours=6),
            end_time=today + timedelta(hours=7),
            status="confirmed",
        ),
        Reservation(
            id="res-010",
            room_id="room-007",
            user_id="user-010",
            title="One-on-One",
            start_time=today + timedelta(days=1, hours=3),
            end_time=today + timedelta(days=1, hours=4),
            status="confirmed",
        ),
    ]

    with get_session(database_url) as session:
        # Merge (upsert) all reservations - insert new or update existing
        for reservation in sample_reservations:
            session.merge(reservation)


if __name__ == "__main__":
    # Initialize database and add seed data when run directly
    print("Initializing database...")
    init_db()
    print("Database initialized successfully.")

    print("Adding seed data...")
    seed_data()
    print("Seed data added successfully.")

    print(f"Database file: {DEFAULT_DATABASE_PATH}")
    print("Done!")
