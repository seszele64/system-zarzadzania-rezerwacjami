"""Timeout-aware concurrency primitives for testing.

This module provides wrapper classes around Python's threading primitives
that enforce mandatory timeouts to prevent tests from hanging indefinitely.

Usage Examples:
    >>> barrier = TimeoutBarrier(2, timeout=5.0)
    >>> try:
    ...     barrier.wait()
    ... except TimeoutBarrierError as e:
    ...     print(f"Barrier timeout: {e}")

    >>> event = TimeoutEvent(timeout=5.0)
    >>> if event.wait():
    ...     print("Event set")
    ... else:
    ...     print("Timeout occurred")

    >>> with ManagedThreadPool(max_workers=4) as pool:
    ...     futures = [pool.submit(task) for task in tasks]
    ...     results = pool.results(futures, timeout=30.0)
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Generic, TypeVar


class TimeoutBarrierError(Exception):
    """Raised when a barrier wait exceeds the timeout.

    This exception includes diagnostic information about the barrier state
    to help debug why the timeout occurred.

    Attributes:
        message: The error message.
        parties: The number of parties expected.
        waiting: The number of threads currently waiting.
        state: The current state of the barrier.
    """

    def __init__(
        self,
        message: str,
        *,
        parties: int = 0,
        waiting: int = 0,
        state: str = "unknown",
    ) -> None:
        """Initialize the exception.

        Args:
            message: The error message.
            parties: Number of parties expected.
            waiting: Number of threads waiting.
            state: Current barrier state.
        """
        super().__init__(message)
        self.parties = parties
        self.waiting = waiting
        self.state = state

    def __str__(self) -> str:
        """Return string representation with diagnostic info."""
        return (
            f"{super().__str__()} "
            f"[parties={self.parties}, waiting={self.waiting}, state={self.state}]"
        )


T = TypeVar("T")


@dataclass
class ThreadResult(Generic[T]):
    """Result from a thread execution.

    Attributes:
        result: The successful result, or None if exception occurred.
        exception: The exception raised, or None if successful.
        thread_id: Identifier of the thread that executed.
    """

    result: T | None = None
    exception: Exception | None = None
    thread_id: int = field(
        default_factory=lambda: threading.current_thread().ident or 0
    )

    @property
    def is_success(self) -> bool:
        """Check if the execution was successful."""
        return self.exception is None

    @property
    def is_failure(self) -> bool:
        """Check if the execution failed."""
        return self.exception is not None


class TimeoutBarrier:
    """Barrier with mandatory timeout enforcement.

    Wraps threading.Barrier to prevent indefinite blocking.
    All wait() calls use a timeout and raise TimeoutBarrierError on timeout.

    Example:
        >>> barrier = TimeoutBarrier(2, timeout=10.0)
        >>> # Thread 1
        >>> try:
        ...     barrier.wait()
        ... except TimeoutBarrierError as e:
        ...     print(f"Timeout: {e}")
        >>> # Thread 2
        >>> try:
        ...     barrier.wait()
        ... except TimeoutBarrierError as e:
        ...     print(f"Timeout: {e}")
    """

    def __init__(
        self,
        parties: int,
        *,
        timeout: float = 10.0,
        action: Callable[[], None] | None = None,
    ) -> None:
        """Initialize the timeout barrier.

        Args:
            parties: Number of threads that must wait before proceeding.
            timeout: Maximum time to wait in seconds. Default: 10.0
            action: Optional callable to execute when barrier is tripped.
        """
        self._parties = parties
        self._timeout = timeout
        self._barrier = threading.Barrier(parties, action)
        self._aborted = False

    def wait(self) -> int:
        """Wait for the barrier with timeout.

        Returns:
            The return value from the underlying barrier wait.

        Raises:
            TimeoutBarrierError: If the wait exceeds the timeout.
            threading.BrokenBarrierError: If the barrier is broken or aborted.
        """
        if self._aborted:
            raise threading.BrokenBarrierError("Barrier has been aborted")

        try:
            # Use timeout to prevent indefinite blocking
            return self._barrier.wait(timeout=self._timeout)
        except threading.BrokenBarrierError:
            # Barrier was broken, likely due to timeout
            # Convert to TimeoutBarrierError with diagnostic info
            waiting = self._barrier.n_waiting
            raise TimeoutBarrierError(
                f"Barrier wait timed out after {self._timeout}s",
                parties=self._parties,
                waiting=waiting,
                state="timed_out",
            ) from None

    def abort(self) -> None:
        """Abort the barrier, releasing all waiting threads.

        This should be called during cleanup to prevent hung threads.
        """
        self._aborted = True
        self._barrier.abort()

    def reset(self) -> None:
        """Reset the barrier to its initial state."""
        self._aborted = False
        self._barrier.reset()

    @property
    def parties(self) -> int:
        """Number of threads required to trip the barrier."""
        return self._parties

    @property
    def n_waiting(self) -> int:
        """Number of threads currently waiting at the barrier."""
        return self._barrier.n_waiting

    @property
    def broken(self) -> bool:
        """Whether the barrier is in a broken state."""
        return self._barrier.broken


class TimeoutEvent:
    """Event with default timeout for wait operations.

    Wraps threading.Event to provide timeout enforcement.
    All wait() calls return False on timeout instead of blocking forever.

    Example:
        >>> event = TimeoutEvent(timeout=5.0)
        >>> if event.wait():
        ...     print("Event was set")
        ... else:
        ...     print("Timeout occurred")
    """

    def __init__(self, *, timeout: float = 5.0) -> None:
        """Initialize the timeout event.

        Args:
            timeout: Default timeout for wait operations in seconds. Default: 5.0
        """
        self._timeout = timeout
        self._event = threading.Event()

    def wait(self, timeout: float | None = None) -> bool:
        """Wait for the event with timeout.

        Args:
            timeout: Timeout in seconds. Uses default if None.

        Returns:
            True if the event was set, False if timeout occurred.
        """
        wait_timeout = timeout if timeout is not None else self._timeout
        return self._event.wait(timeout=wait_timeout)

    def set(self) -> None:
        """Set the event, waking all waiting threads."""
        self._event.set()

    def clear(self) -> None:
        """Clear the event, making wait() block again."""
        self._event.clear()

    def is_set(self) -> bool:
        """Check if the event is set."""
        return self._event.is_set()

    @property
    def timeout(self) -> float:
        """The default timeout value."""
        return self._timeout


class ManagedThreadPool:
    """Context manager for ThreadPoolExecutor with automatic cleanup.

    Ensures proper resource cleanup even when exceptions occur.
    Provides timeout handling for result collection.

    Example:
        >>> with ManagedThreadPool(max_workers=4) as pool:
        ...     futures = [pool.submit(lambda: some_work(i)) for i in range(4)]
        ...     results = pool.results(futures, timeout=30.0)
        ...     for result in results:
        ...         print(result.result)
    """

    def __init__(
        self,
        max_workers: int | None = None,
        *,
        default_result_timeout: float = 30.0,
    ) -> None:
        """Initialize the managed thread pool.

        Args:
            max_workers: Maximum number of worker threads. Default: CPU count.
            default_result_timeout: Default timeout for result collection. Default: 30.0
        """
        self._max_workers = max_workers
        self._default_result_timeout = default_result_timeout
        self._executor: ThreadPoolExecutor | None = None
        self._futures: list[Future[Any]] = []

    def __enter__(self) -> ManagedThreadPool:
        """Enter the context, creating the executor.

        Returns:
            This ManagedThreadPool instance.
        """
        self._executor = ThreadPoolExecutor(max_workers=self._max_workers)
        self._futures = []
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Exit the context, cleaning up resources.

        Cancels pending futures and shuts down the executor.
        """
        if self._executor is not None:
            # Cancel any pending futures
            for future in self._futures:
                if not future.done():
                    future.cancel()

            # Shutdown the executor
            self._executor.shutdown(wait=True)
            self._executor = None

    def submit(
        self,
        fn: Callable[..., T],
        *args: Any,
        **kwargs: Any,
    ) -> Future[T]:
        """Submit a function to be executed in the thread pool.

        Args:
            fn: Function to execute.
            *args: Positional arguments for the function.
            **kwargs: Keyword arguments for the function.

        Returns:
            A Future representing the execution.

        Raises:
            RuntimeError: If the pool is not active (not in context).
        """
        if self._executor is None:
            raise RuntimeError(
                "ManagedThreadPool not in context - use 'with' statement"
            )

        future = self._executor.submit(fn, *args, **kwargs)
        self._futures.append(future)
        return future

    def results(
        self,
        futures: list[Future[T]],
        *,
        timeout: float | None = None,
    ) -> list[ThreadResult[T]]:
        """Collect results from futures with timeout.

        Args:
            futures: List of futures to collect results from.
            timeout: Maximum time to wait for all results. Uses default if None.

        Returns:
            List of ThreadResult objects, one per future.
        """
        timeout_val = timeout if timeout is not None else self._default_result_timeout
        results: list[ThreadResult[T]] = []

        for future in futures:
            try:
                result = future.result(timeout=timeout_val)
                results.append(ThreadResult(result=result))
            except Exception as e:
                results.append(ThreadResult(exception=e))

        return results

    def cancel_all(self) -> int:
        """Cancel all pending futures.

        Returns:
            Number of futures that were cancelled.
        """
        cancelled = 0
        for future in self._futures:
            if not future.done():
                if future.cancel():
                    cancelled += 1
        return cancelled
