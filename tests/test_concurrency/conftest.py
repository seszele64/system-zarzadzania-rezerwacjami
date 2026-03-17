"""Thread-safe fixtures for concurrency testing.

This module provides fixtures specifically designed for testing concurrent
operations in a thread-safe manner. Each test gets its own database instance
to ensure isolation between concurrent test executions.
"""

from __future__ import annotations

import threading
from contextlib import contextmanager
from datetime import datetime
from typing import Any
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel

from models import Reservation, Room
from models.exceptions import RoomUnavailableError
from repositories import SQLiteReservationRepository, SQLiteRoomRepository
from services.reservation_service import ReservationService


class ThreadLocalSessionFactory:
    """Thread-local session factory for concurrent testing.

    This factory creates separate sessions for each thread, ensuring
    that concurrent tests don't interfere with each other.
    """

    def __init__(self, engine: Any) -> None:
        """Initialize with a shared engine.

        Args:
            engine: SQLAlchemy engine to use for sessions.
        """
        self._engine = engine
        self._local = threading.local()

    def get_session(self) -> Session:
        """Get or create a session for the current thread.

        Returns:
            A SQLModel Session for the current thread.
        """
        if not hasattr(self._local, "session"):
            self._local.session = Session(self._engine)
        return self._local.session

    def close_current_session(self) -> None:
        """Close the session for the current thread if it exists."""
        if hasattr(self._local, "session"):
            self._local.session.close()
            del self._local.session


@pytest.fixture
def concurrency_engine():
    """Create an in-memory SQLite engine for concurrent testing.

    Uses check_same_thread=False to allow multi-threaded access.

    Returns:
        SQLAlchemy engine configured for concurrent testing.
    """
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False, "timeout": 30},
        poolclass=StaticPool,
        echo=False,
    )
    SQLModel.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session_factory(concurrency_engine):
    """Create a thread-local session factory.

    Args:
        concurrency_engine: The shared database engine.

    Returns:
        ThreadLocalSessionFactory instance.
    """
    return ThreadLocalSessionFactory(concurrency_engine)


@pytest.fixture
def test_room(concurrency_engine) -> Room:
    """Create a test room in the database.

    Args:
        concurrency_engine: Database engine.

    Returns:
        The created Room instance.
    """
    with Session(concurrency_engine) as session:
        room = Room(
            id="test-room-001",
            name="Test Conference Room",
            capacity=10,
            location="Test Floor 1",
            amenities=["projector", "whiteboard"],
        )
        session.add(room)
        session.commit()
        session.refresh(room)
        return room


@pytest.fixture
def reservation_service_factory(session_factory, test_room):
    """Create a factory for ReservationService instances.

    Each call returns a new service instance with its own thread-local session.

    Args:
        session_factory: Thread-local session factory.
        test_room: The test room to use.

    Returns:
        A callable that returns a new ReservationService instance.
    """

    def _create_service() -> tuple[ReservationService, threading.Event]:
        """Create a new service and a completion event.

        Returns:
            Tuple of (ReservationService, completion_event).
        """
        session = session_factory.get_session()
        reservation_repo = SQLiteReservationRepository(session)
        room_repo = SQLiteRoomRepository(session)
        service = ReservationService(reservation_repo, room_repo)
        completion_event = threading.Event()
        return service, completion_event

    return _create_service


@contextmanager
def reservation_time_slot(hours_offset: int = 1) -> tuple[datetime, datetime]:
    """Generate a unique time slot for reservation testing.

    Args:
        hours_offset: Hours from now to start the reservation.

    Yields:
        Tuple of (start_time, end_time).
    """
    # Use a fixed date with unique identifiers based on uuid
    # to avoid any chance of collision
    base_date = datetime(2025, 1, 1, 9, 0)  # Fixed date for consistency
    # Add offset based on thread id to minimize collision
    thread_id = threading.current_thread().ident or 0
    offset = (hours_offset * 3600) + (thread_id % 3600)

    start_time = datetime.fromtimestamp(base_date.timestamp() + offset)
    end_time = datetime.fromtimestamp(start_time.timestamp() + 3600)  # 1 hour duration

    yield start_time, end_time


@pytest.fixture
def concurrent_reservation_params():
    """Provide consistent parameters for concurrent reservation tests.

    Returns:
        Dictionary with reservation parameters.
    """
    return {
        "room_id": "test-room-001",
        "title": "Concurrent Test Reservation",
    }


class ConcurrentTestHelper:
    """Helper class for managing concurrent test execution.

    This class provides utilities for coordinating concurrent threads
    and collecting their results.
    """

    def __init__(self, num_workers: int) -> None:
        """Initialize the helper.

        Args:
            num_workers: Number of concurrent workers.
        """
        self.num_workers = num_workers
        self.results: list[Any] = []
        self.errors: list[Exception] = []
        self.barrier = threading.Barrier(num_workers)
        self.lock = threading.Lock()

    def record_result(self, result: Any) -> None:
        """Record a successful result.

        Args:
            result: The result to record.
        """
        with self.lock:
            self.results.append(result)

    def record_error(self, error: Exception) -> None:
        """Record an error.

        Args:
            error: The exception that occurred.
        """
        with self.lock:
            self.errors.append(error)

    def wait_and_execute(self, func: callable) -> Any:
        """Wait for all threads to be ready, then execute.

        This ensures all threads start simultaneously to maximize
        the chance of detecting race conditions.

        Args:
            func: The function to execute.

        Returns:
            The result of the function or the exception raised.
        """
        try:
            self.barrier.wait()
            return func()
        except Exception as e:
            self.record_error(e)
            raise

    def get_successes(self) -> list[Any]:
        """Get all successful results.

        Returns:
            List of successful results.
        """
        return [r for r in self.results if not isinstance(r, Exception)]

    def get_failures(self) -> list[Exception]:
        """Get all failure exceptions.

        Returns:
            List of exceptions from failed operations.
        """
        return list(self.errors)


@pytest.fixture
def concurrent_test_helper():
    """Provide a factory for ConcurrentTestHelper instances.

    Returns:
        A callable that creates ConcurrentTestHelper instances.
    """

    def _create_helper(num_workers: int) -> ConcurrentTestHelper:
        return ConcurrentTestHelper(num_workers)

    return _create_helper
