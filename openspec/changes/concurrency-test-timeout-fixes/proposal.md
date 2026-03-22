# Proposal: Concurrency Test Timeout Infrastructure

## Intent

Concurrency tests freeze/hang indefinitely when threads crash before reaching synchronization barriers. The `barrier.wait()` and `event.wait()` calls have no timeout protection, causing threads to block forever. This leads to CI/CD pipeline stalls that require manual intervention to resolve. This proposal introduces timeout-aware synchronization primitives to make tests fail fast with clear error messages instead of hanging indefinitely.

## Scope

**In scope:**
- Create timeout-aware wrappers for `Barrier` and `Event` synchronization primitives (`TimeoutBarrier`, `TimeoutEvent`)
- Add `ManagedThreadPool` class for proper thread pool cleanup and error handling
- Update pytest fixtures with automatic cleanup to prevent resource leaks
- Migrate existing concurrency tests to use timeout-aware primitives
- Add descriptive error messages and debugging information when timeouts occur

**Out of scope:**
- Changes to production code or business logic
- Performance optimization of the reservation system
- Changes to non-concurrency tests
- Database schema modifications

## Approach

Implement wrapper classes (`TimeoutBarrier`, `TimeoutEvent`) that enforce mandatory timeouts on Python threading primitives. Create a `ManagedThreadPool` context manager for automatic resource cleanup. Update pytest fixtures to use these new primitives and provide automatic cleanup hooks. Migrate existing concurrency tests in `tests/test_concurrency/` to use the new timeout-aware primitives.

## Capabilities

### New Capabilities

- `concurrency-timeouts`: Timeout-aware synchronization primitives for concurrent testing
  - Provides `TimeoutBarrier` with configurable timeout and clear error messages
  - Provides `TimeoutEvent` with wait timeout support
  - Includes `ManagedThreadPool` for controlled parallel test execution
  - Automatic cleanup hooks in pytest fixtures to prevent resource leaks

### Modified Capabilities

<!-- No existing capability requirements are being changed - this is purely test infrastructure -->

## Impact

- **Affected Code**: `tests/test_concurrency/` directory
- **Test Reliability**: Significantly improved - tests will fail fast with clear messages instead of hanging
- **CI/CD Stability**: Pipeline stalls eliminated; automatic timeout failures instead of manual intervention
- **Production Code**: No impact - this is test-only infrastructure
