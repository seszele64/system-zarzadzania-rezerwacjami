"""Thread-safe fixtures for concurrency testing.

This module provides fixtures specifically designed for testing concurrent
operations in a thread-safe manner. Each test gets its own database instance
to ensure isolation between concurrent test executions.
"""

from __future__ import annotations

import threading
import warnings
from collections.abc import Callable
from contextlib import contextmanager, suppress
from datetime import datetime
from typing import Any, TypeVar

import pytest
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel

from models import Room, User
from models.role import Role
from repositories import SQLiteReservationRepository, SQLiteRoomRepository
from repositories.base import UserRepository
from services.authorization_service import AuthorizationService
from services.reservation_service import ReservationService
from tests.test_concurrency.helpers import (
    ManagedThreadPool,
    TimeoutBarrier,
    TimeoutEvent,
)

T = TypeVar("T")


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


class InMemoryUserRepository(UserRepository):
    """In-memory user repository for testing.

    This repository creates users on-demand when they are looked up,
    which simplifies test setup for concurrency tests.
    """

    def __init__(self) -> None:
        self._users: dict[str, User] = {}

    def get(self, user_id: str) -> User | None:
        if user_id not in self._users:
            # Auto-create user with default values for testing
            self._users[user_id] = User(
                id=user_id,
                name=f"Test User {user_id}",
                email=f"{user_id}@test.com",
                role=Role.USER,
                is_active=True,
            )
        return self._users[user_id]

    def get_all(self) -> list[User]:
        return list(self._users.values())


@pytest.fixture
def mock_user_repo() -> UserRepository:
    """Create an in-memory user repository for testing.

    Returns:
        An InMemoryUserRepository instance.
    """
    return InMemoryUserRepository()


@pytest.fixture
def auth_service(mock_user_repo: UserRepository) -> AuthorizationService:
    """Create an authorization service for testing.

    Args:
        mock_user_repo: The user repository to use.

    Returns:
        An AuthorizationService instance.
    """
    return AuthorizationService(mock_user_repo)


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

    .. deprecated::
        Use TimeoutAwareConcurrentTestHelper instead. This class uses
        threading.Barrier which can hang indefinitely if threads crash.
        TimeoutAwareConcurrentTestHelper uses TimeoutBarrier with mandatory
        timeouts to prevent test hangs.

    This class provides utilities for coordinating concurrent threads
    and collecting their results.
    """

    def __init__(self, num_workers: int) -> None:
        """Initialize the helper.

        Args:
            num_workers: Number of concurrent workers.
        """
        warnings.warn(
            "ConcurrentTestHelper is deprecated. Use "
            "TimeoutAwareConcurrentTestHelper instead. "
            "This class may cause tests to hang indefinitely "
            "if threads crash before reaching barriers.",
            DeprecationWarning,
            stacklevel=2,
        )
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


class TimeoutAwareConcurrentTestHelper:
    """Helper class for managing concurrent test execution with timeouts.

    This class provides utilities for coordinating concurrent threads
    with mandatory timeout enforcement to prevent indefinite hangs.
    Replaces the older ConcurrentTestHelper class.

    Example:
        >>> helper = TimeoutAwareConcurrentTestHelper(2)
        >>> def task():
        ...     return helper.wait_and_execute(lambda: "done")
        >>> # Run tasks concurrently
    """

    def __init__(
        self,
        num_workers: int,
        *,
        barrier_timeout: float = 10.0,
        event_timeout: float = 5.0,
    ) -> None:
        """Initialize the helper.

        Args:
            num_workers: Number of concurrent workers.
            barrier_timeout: Timeout for barrier waits in seconds. Default: 10.0
            event_timeout: Timeout for event waits in seconds. Default: 5.0
        """
        self.num_workers = num_workers
        self._barrier_timeout = barrier_timeout
        self._event_timeout = event_timeout
        self.results: list[Any] = []
        self.errors: list[Exception] = []
        self._barrier: TimeoutBarrier | None = None
        self._events: list[TimeoutEvent] = []
        self._lock = threading.Lock()
        self._initialized = False

    def _ensure_barrier(self) -> TimeoutBarrier:
        """Get or create the synchronization barrier."""
        if self._barrier is None:
            self._barrier = TimeoutBarrier(
                self.num_workers,
                timeout=self._barrier_timeout,
            )
        return self._barrier

    def create_event(self) -> TimeoutEvent:
        """Create a new timeout-aware event.

        Returns:
            A new TimeoutEvent instance.
        """
        event = TimeoutEvent(timeout=self._event_timeout)
        self._events.append(event)
        return event

    def record_result(self, result: Any) -> None:
        """Record a successful result.

        Args:
            result: The result to record.
        """
        with self._lock:
            self.results.append(result)

    def record_error(self, error: Exception) -> None:
        """Record an error.

        Args:
            error: The exception that occurred.
        """
        with self._lock:
            self.errors.append(error)

    def wait_and_execute(self, func: Callable[..., T], *args: Any, **kwargs: Any) -> T:
        """Wait for all threads to be ready, then execute.

        This ensures all threads start simultaneously to maximize
        the chance of detecting race conditions.

        Args:
            func: The function to execute.
            *args: Positional arguments for the function.
            **kwargs: Keyword arguments for the function.

        Returns:
            The result of the function.

        Raises:
            TimeoutBarrierError: If the barrier wait times out.
            Exception: Any exception raised by the function.
        """
        barrier = self._ensure_barrier()
        try:
            barrier.wait()
            result = func(*args, **kwargs)
            self.record_result(result)
            return result
        except Exception as e:
            self.record_error(e)
            raise

    def wait_for_event(
        self,
        event: TimeoutEvent,
        timeout: float | None = None,
    ) -> bool:
        """Wait for an event with timeout.

        Args:
            event: The event to wait for.
            timeout: Optional timeout override. Uses default if None.

        Returns:
            True if event was set, False if timeout occurred.
        """
        return event.wait(timeout=timeout)

    def synchronized_execute(
        self,
        func: Callable[..., T],
        *args: Any,
        **kwargs: Any,
    ) -> T:
        """Execute a function after synchronizing at the barrier.

        Alias for wait_and_execute for clarity.

        Args:
            func: The function to execute.
            *args: Positional arguments.
            **kwargs: Keyword arguments.

        Returns:
            The result of the function.
        """
        return self.wait_and_execute(func, *args, **kwargs)

    def get_successes(self) -> list[Any]:
        """Get all successful results.

        Returns:
            List of successful results.
        """
        with self._lock:
            return [r for r in self.results if not isinstance(r, Exception)]

    def get_failures(self) -> list[Exception]:
        """Get all failure exceptions.

        Returns:
            List of exceptions from failed operations.
        """
        with self._lock:
            return list(self.errors)

    def cleanup(self) -> None:
        """Cleanup all synchronization primitives.

        This should be called after tests to release any waiting threads.
        """
        if self._barrier is not None:
            self._barrier.abort()
            self._barrier = None
        for event in self._events:
            event.set()  # Release any threads waiting on events
        self._events.clear()


@pytest.fixture
def timeout_barrier():
    """Provide a factory for TimeoutBarrier instances with cleanup.

    Yields:
        A callable that creates TimeoutBarrier instances.

    Example:
        >>> def test_concurrent(barrier_factory):
        ...     barrier = barrier_factory(2, timeout=5.0)
        ...     # Use barrier in test
    """
    barriers: list[TimeoutBarrier] = []

    def _create_barrier(parties: int, *, timeout: float = 10.0) -> TimeoutBarrier:
        barrier = TimeoutBarrier(parties, timeout=timeout)
        barriers.append(barrier)
        return barrier

    yield _create_barrier

    # Cleanup: abort all barriers to release waiting threads
    for barrier in barriers:
        with suppress(Exception):
            barrier.abort()


@pytest.fixture
def managed_thread_pool():
    """Provide a ManagedThreadPool context manager.

    Yields:
        A callable that creates ManagedThreadPool context managers.

    Example:
        >>> def test_parallel(pool_factory):
        ...     with pool_factory(max_workers=4) as pool:
        ...         futures = [pool.submit(task) for task in tasks]
        ...         results = pool.results(futures)
    """
    pools: list[ManagedThreadPool] = []

    def _create_pool(
        max_workers: int | None = None,
        *,
        default_result_timeout: float = 30.0,
    ) -> ManagedThreadPool:
        pool = ManagedThreadPool(
            max_workers=max_workers,
            default_result_timeout=default_result_timeout,
        )
        pools.append(pool)
        return pool

    yield _create_pool

    # Cleanup is handled by context manager, but ensure all pools are done
    for pool in pools:
        if hasattr(pool, "_executor") and pool._executor is not None:
            with suppress(Exception):
                pool._executor.shutdown(wait=False)


@pytest.fixture
def concurrent_helper():
    """Provide a factory for TimeoutAwareConcurrentTestHelper instances.

    This fixture automatically cleans up after tests to prevent
    resource leaks from hanging barriers or events.

    Yields:
        A callable that creates TimeoutAwareConcurrentTestHelper instances.

    Example:
        >>> def test_concurrent(helper_factory):
        ...     helper = helper_factory(4, barrier_timeout=10.0)
        ...     # Use helper in test
    """
    helpers: list[TimeoutAwareConcurrentTestHelper] = []

    def _create_helper(
        num_workers: int,
        *,
        barrier_timeout: float = 10.0,
        event_timeout: float = 5.0,
    ) -> TimeoutAwareConcurrentTestHelper:
        helper = TimeoutAwareConcurrentTestHelper(
            num_workers,
            barrier_timeout=barrier_timeout,
            event_timeout=event_timeout,
        )
        helpers.append(helper)
        return helper

    yield _create_helper

    # Cleanup: abort all barriers and set all events
    for helper in helpers:
        with suppress(Exception):
            helper.cleanup()
