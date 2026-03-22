# Delta for infrastructure

## MODIFIED Requirements

### Requirement: ReservationRepository concurrency control alignment
Per ADR-0005, the system SHALL use file-based exclusive locking via `fcntl.flock()` to acquire an exclusive lock on the database file before performing check-and-save operations. This prevents race conditions across both threads and processes. The `exclusive_transaction()` context manager acquires a shared lock initially, then escalates to an exclusive lock before the critical section, ensuring atomic check-and-create operations.

#### Scenario: Acquiring exclusive transaction successfully
- Given: No other transaction holds an exclusive lock
- When: Caller enters the exclusive_transaction() context manager
- Then: The system SHALL acquire an exclusive lock using fcntl.flock()
- And: yield control to the caller
- And: upon exit, release the lock and commit the transaction

#### Scenario: Handling database locked error with retry
- Given: Another connection holds a lock on the database
- When: Caller enters exclusive_transaction()
- And: the database returns "database is locked" error
- Then: The system SHALL retry with exponential backoff
- And: if all retries exhaust, raise RoomReservationError

#### Scenario: Exclusive transaction prevents concurrent bookings
- Given: Transaction A is inside exclusive_transaction() performing a booking
- When: Transaction B attempts to enter exclusive_transaction() for the same room/time
- Then: Transaction B SHALL block until Transaction A completes
- And: Transaction B SHALL see the updated state after Transaction A commits

### Requirement: ReservationRepository pagination interface
The ReservationRepository abstract base class SHALL include abstract method definitions for paginated queries to ensure consistent implementation.

#### Scenario: SQLite implementation provides paginated methods
- Given: SQLiteReservationRepository implements ReservationRepository
- When: The implementation is complete
- Then: It SHALL provide get_all_paginated() method
- And: It SHALL provide find_by_user_id_paginated() method

## ADDED Requirements

### Requirement: ReservationRepository pagination methods
The system SHALL provide paginated methods to query reservations efficiently from the repository layer.

#### Scenario: Retrieving first page of all reservations
- Given: Caller invokes get_all_paginated(page=1, page_size=10)
- And: 25 reservations exist
- When: The pagination request is submitted
- Then: The result SHALL contain 10 reservations
- And: result.total SHALL be 25
- And: result.total_pages SHALL be 3

#### Scenario: Retrieving filtered paginated reservations
- Given: Caller invokes get_all_paginated(page=1, page_size=10, active_only=True)
- And: 25 reservations exist with various statuses
- When: The pagination request is submitted
- Then: The result SHALL contain only confirmed reservations
- And: result.total SHALL reflect only confirmed reservations

#### Scenario: Retrieving paginated reservations for a user
- Given: Caller invokes find_by_user_id_paginated("user-001", page=1, page_size=5)
- And: user-001 has 12 reservations
- And: user-002 has 3 reservations
- When: The pagination request is submitted
- Then: The result SHALL contain 5 reservations
- And: all items SHALL have user_id equal to "user-001"
- And: result.total SHALL be 12
- And: items SHALL be ordered by start_time ascending

#### Scenario: Retrieving second page of user reservations
- Given: Caller invokes find_by_user_id_paginated("user-001", page=3, page_size=5)
- And: user-001 has 12 reservations
- When: The pagination request is submitted
- Then: The result SHALL contain 2 reservations (page 3 of 3)

#### Scenario: Filtering cancelled reservations in paginated query
- Given: Caller invokes find_by_user_id_paginated("user-001", page=1, page_size=10, active_only=True)
- And: user-001 has 8 confirmed and 4 cancelled reservations
- When: The pagination request is submitted
- Then: The result SHALL contain only the 8 confirmed reservations
- And: result.total SHALL be 8

## REMOVED Requirements

None - This change only modifies and adds functionality.
