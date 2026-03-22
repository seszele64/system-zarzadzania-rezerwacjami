# Design: Concurrency Test Timeout Fixes

## Technical Approach

### Components

1. **TimeoutBarrier Class** (Decorator Pattern)
   - Wraps threading.Barrier with mandatory timeout
   - Converts indefinite blocking to TimeoutBarrierError
   - Provides abort() for emergency release
   - Location: tests/test_concurrency/helpers.py

2. **TimeoutEvent Class**
   - Wraps threading.Event with default timeout
   - Returns False on timeout instead of blocking forever
   - Location: tests/test_concurrency/helpers.py

3. **ManagedThreadPool Class** (Unit of Work Pattern)
   - Context manager for ThreadPoolExecutor
   - Automatic cancellation of pending futures on exception
   - Proper executor shutdown in cleanup
   - Result collection with timeout handling
   - Location: tests/test_concurrency/helpers.py

4. **TimeoutAwareConcurrentTestHelper Class**
   - Replaces existing ConcurrentTestHelper
   - Uses TimeoutBarrier and TimeoutEvent internally
   - Tracks synchronization state for debugging
   - Provides create_event(), synchronized_execute(), wait_for_event()
   - Location: tests/test_concurrency/conftest.py

5. **Pytest Fixtures**
   - `timeout_barrier` - Creates TimeoutBarrier instances with cleanup
   - `managed_thread_pool` - Creates ManagedThreadPool with cleanup
   - `concurrent_helper` - Creates TimeoutAwareConcurrentTestHelper with cleanup
   - All fixtures abort/release resources on teardown
   - Location: tests/test_concurrency/conftest.py

## Architecture Decisions

### Decision: Wrapper Classes vs Inline Timeouts
**Chosen:** Wrapper classes (TimeoutBarrier, TimeoutEvent)
**Pros:** Centralized, DRY, consistent, testable, debuggable
**Cons:** Slight refactoring needed
**Rationale:** Better than scattered inline timeouts

### Decision: Context Manager for Thread Pools
**Chosen:** ManagedThreadPool with __enter__/__exit__
**Pros:** Automatic cleanup guaranteed even on exceptions
**Cons:** Requires using 'with' statement
**Rationale:** Pythonic pattern, ensures resource release

### Decision: Default Timeout Values
- Barrier wait: 10 seconds (thread coordination)
- Event wait: 5 seconds (signal wait)
- Future result: 30 seconds (overall operation)
**Rationale:** Conservative defaults prevent CI flakiness

## File Changes
- `tests/test_concurrency/helpers.py` (NEW) - Timeout-aware utilities
- `tests/test_concurrency/conftest.py` (MODIFY) - New fixtures and helper
- `tests/test_concurrency/test_exclusive_transaction.py` (MODIFY) - Migrate to new primitives
- `tests/test_concurrency/test_reservation_race_condition.py` (MODIFY) - Migrate to new primitives  
- `tests/test_concurrency/test_stress.py` (MODIFY) - Migrate to new primitives

## Migration Strategy
1. Phase 1: Create helpers.py with new classes
2. Phase 2: Update conftest.py with new fixtures
3. Phase 3: Migrate tests one file at a time
4. Phase 4: Deprecate old ConcurrentTestHelper

## Error Handling
- TimeoutBarrierError: Clear message with barrier state
- TimeoutError: Which thread/operation timed out
- BrokenBarrierError: Proper handling when barrier aborted
