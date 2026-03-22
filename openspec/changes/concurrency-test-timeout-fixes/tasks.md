# Tasks

## Phase 1: Create Helper Utilities ✅
- [x] Create `tests/test_concurrency/helpers.py` file
- [x] Implement `TimeoutBarrier` class with timeout enforcement
- [x] Implement `TimeoutBarrierError` exception class
- [x] Implement `TimeoutEvent` class with default timeout
- [x] Implement `ManagedThreadPool` class with context manager
- [x] Implement `ThreadResult` dataclass
- [x] Add module docstrings and type hints
- [x] Run tests to verify helpers module loads correctly

## Phase 2: Update Fixtures ✅
- [x] Add `TimeoutAwareConcurrentTestHelper` class to `conftest.py`
- [x] Add `timeout_barrier` fixture with cleanup
- [x] Add `managed_thread_pool` fixture with cleanup
- [x] Add `concurrent_helper` fixture with cleanup
- [x] Update existing fixture imports if needed
- [x] Verify fixtures work with simple test

## Phase 3: Migrate test_exclusive_transaction.py ✅
- [x] Update imports to use new helpers
- [x] Replace `threading.Barrier` with `TimeoutBarrier` in test_exclusive_transaction_blocks_concurrent_writes
- [x] Replace `barrier.wait()` with timeout-aware version (line 75, 107)
- [x] Replace `event.wait()` with timeout-aware version (line 98)
- [x] Replace barrier in test_multiple_concurrent_transactions_serialized (line 326)
- [x] Replace barrier in test_exclusive_transaction_busy_timeout_handling (lines 263, 273)
- [x] Replace event.wait() in test_exclusive_transaction_busy_timeout_handling (line 272)
- [x] Run tests to verify they pass

## Phase 4: Migrate test_reservation_race_condition.py ✅
- [x] Update imports to use new helpers
- [x] Replace barriers in test_10_concurrent_reservations (line 65)
- [x] Replace barriers in test_concurrent_requests_same_room_only_one_succeeds (line 165)
- [x] Replace barriers in test_different_time_slots_concurrent (line 237)
- [x] Replace barriers in test_mixed_concurrent_reads_and_writes (line 311)
- [x] Replace barriers in test_rapid_concurrent_reservations_timing (line 394)
- [x] Run tests to verify they pass

## Phase 5: Migrate test_stress.py ✅
- [x] Update imports to use new helpers
- [x] Replace barriers in test_fifty_concurrent_reservations (line 60)
- [x] Replace barriers in test_eventual_consistency_after_commit (line 138)
- [x] Replace barriers in test_eventual_consistency_under_contention (line 251)
- [x] Replace barriers in test_reservation_service_thread_safety (line 280)
- [x] Replace barriers in test_high_contention_same_room (line 422)
- [x] Run tests to verify they pass

## Phase 6: Cleanup and Documentation ✅
- [x] Add deprecation warning to old `ConcurrentTestHelper` (if keeping temporarily)
- [x] Update test file docstrings
- [x] Add usage examples in helpers.py docstring
- [x] Run full concurrency test suite
- [x] Verify all tests pass with new timeout-aware primitives

## Phase 7: Validation ✅
- [x] Run `openspec validate concurrency-test-timeout-fixes`
- [x] Verify all artifacts pass validation
- [x] Check format compliance
- [x] Review for completeness