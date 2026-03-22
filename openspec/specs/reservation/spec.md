# Delta for reservation-management

## ADDED Requirements

### Requirement 1: Reservation Creation
**SHALL** allow users to create reservations for available rooms at specified date/time ranges.

#### Scenario: Create a valid reservation
- **WHEN** A room exists and is available for the requested time and user provides room ID, user ID, start time, and end time
- **THEN** The system creates the reservation and the reservation is persisted to the database

#### Scenario: Create reservation for non-existent room
- **WHEN** The specified room ID does not exist and user attempts to create a reservation
- **THEN** The system raises a RoomNotFoundError and no reservation is created

#### Scenario: Create reservation with invalid time range
- **WHEN** User provides end time before start time and attempts to create a reservation
- **THEN** The system displays validation error and no reservation is created

#### Scenario: Create reservation for unavailable room
- **WHEN** The room is already booked for the requested time and user attempts to create an overlapping reservation
- **THEN** The system raises RoomUnavailableError and no reservation is created

#### Scenario: Create reservation in the past
- **WHEN** User provides start time in the past and attempts to create a reservation
- **THEN** The system displays validation error about past dates and no reservation is created

### Requirement 2: Reservation Retrieval
**SHALL** provide functionality to retrieve individual reservations and list reservations by various criteria.

#### Scenario: Get reservation by ID
- **WHEN** A reservation with a known ID exists and user requests the reservation by ID
- **THEN** The system returns the reservation details

#### Scenario: List reservations for a room
- **WHEN** Multiple reservations exist for a specific room and user requests reservations for that room
- **THEN** The system returns all reservations for the room sorted by start time

#### Scenario: List reservations for a user
- **WHEN** A user has made multiple reservations and user requests their reservations
- **THEN** The system returns all reservations for that user

#### Scenario: List reservations with date range filter
- **WHEN** User requests reservations for a room within a specific date range
- **THEN** System returns only reservations where start_time falls within the range
- **AND** Results are sorted by start_time ascending

#### Scenario: Pagination of reservation list
- **WHEN** Room has more than 50 reservations and user requests reservation list
- **THEN** System returns paginated results with default page size of 50
- **AND** Provides total count and pagination metadata

#### Scenario: List reservations including cancelled
- **WHEN** User requests reservations with include_cancelled=true parameter
- **THEN** System returns both active and cancelled reservations
- **AND** Each reservation includes status field

#### Scenario: Get reservation with room details
- **WHEN** User retrieves a reservation by ID with expand=room parameter
- **THEN** System returns reservation with full room object included
- **AND** Room includes name, location, and capacity

#### Scenario: List reservations returns empty list
- **WHEN** User requests reservations for a room with no bookings
- **THEN** System returns empty array
- **AND** HTTP status is 200 OK

### Requirement 3: Reservation Update
**SHALL** allow users to modify existing reservation time ranges.

#### Scenario: Update reservation time successfully
- **WHEN** An existing reservation and the room is available for new time and user updates start and/or end time
- **THEN** The system updates the reservation and changes are reflected immediately

#### Scenario: Update reservation to conflicting time
- **WHEN** An existing reservation and user updates to a time that conflicts with another reservation
- **THEN** The system raises RoomUnavailableError and the reservation remains unchanged

#### Scenario: Update to same time (no change)
- **WHEN** User updates reservation with identical start_time and end_time
- **THEN** System accepts the request
- **AND** Returns "No changes detected" or silently succeeds

#### Scenario: Extend reservation end time
- **WHEN** User extends reservation end_time to a later conflict-free time
- **AND** The new time slot is available
- **THEN** System updates the reservation successfully

#### Scenario: Shorten reservation duration
- **WHEN** User reduces reservation duration by changing end_time earlier
- **THEN** System updates the reservation successfully
- **AND** The freed time slot becomes available for booking

#### Scenario: Update non-existent reservation
- **WHEN** User attempts to update a reservation that does not exist
- **THEN** System raises ReservationNotFoundError
- **AND** No changes are made

### Requirement 4: Reservation Cancellation
**SHALL** allow users to cancel existing reservations.

#### Scenario: Cancel an existing reservation
- **WHEN** An existing confirmed reservation and user requests cancellation
- **THEN** The system marks the reservation as cancelled and the room becomes available for the cancelled time slot

#### Scenario: Cancel non-existent reservation
- **WHEN** No reservation with the specified ID exists and user attempts to cancel
- **THEN** The system raises appropriate error

### Requirement 5: Reservation Conflict Detection
**SHALL** detect and prevent double-booking of rooms for overlapping time periods.

#### Scenario: Detect exact time overlap
- **WHEN** Room has a reservation from 9:00 to 10:00 and user attempts to book same room from 9:00 to 10:00
- **THEN** The system prevents the booking

#### Scenario: Detect partial time overlap (new starts during existing)
- **WHEN** Room has a reservation from 9:00 to 10:00 and user attempts to book same room from 9:30 to 10:30
- **THEN** The system prevents the booking

#### Scenario: Detect partial time overlap (new ends during existing)
- **WHEN** Room has a reservation from 9:00 to 10:00 and user attempts to book same room from 8:00 to 9:30
- **THEN** The system prevents the booking

#### Scenario: Allow adjacent reservations
- **WHEN** Room has a reservation from 9:00 to 10:00 and user attempts to book same room from 10:00 to 11:00
- **THEN** The system allows the booking (no overlap)

#### Scenario: New reservation completely contains existing
- **WHEN** Room has reservation from 10:00 to 12:00 and user attempts to book same room from 9:00 to 13:00
- **THEN** The system prevents the booking
- **AND** Displays overlap conflict message

#### Scenario: Existing reservation completely contains new
- **WHEN** Room has reservation from 9:00 to 17:00 and user attempts to book same room from 10:00 to 12:00
- **THEN** The system prevents the booking
- **AND** Displays overlap conflict message

### Requirement 6: Concurrent Reservation Protection
**SHALL** prevent double-booking when multiple users attempt concurrent reservations for the same room and time slot.

#### Scenario: Concurrent booking - first user succeeds
- **WHEN** User A and User B simultaneously attempt to book the same room/time slot
- **AND** User A's request begins processing first
- **THEN** User A's reservation is created successfully
- **AND** User A receives confirmation

#### Scenario: Concurrent booking - second user fails gracefully
- **WHEN** User A and User B simultaneously attempt to book the same room/time slot
- **AND** User A's reservation completes first
- **THEN** User B receives RoomUnavailableError
- **AND** The error message indicates the room is no longer available
- **AND** No partial or duplicate reservation is created

#### Scenario: Exclusive transaction prevents race condition
- **WHEN** A reservation creation is in progress
- **THEN** The system holds an exclusive database lock
- **AND** No other reservation operation for that room can read/write
- **AND** The lock is released after completion (success or failure)

#### Scenario: Database busy handling
- **WHEN** The database is locked by another transaction
- **THEN** The system waits up to the configured timeout
- **AND** If timeout expires, returns a clear error message
- **AND** The user can retry the operation

#### Scenario: No stale availability displayed after booking
- **WHEN** User A completes a reservation for Room X at 9:00-10:00
- **AND** User B has the availability page open
- **THEN** User B should refresh to see updated availability
- **NOTE**: Real-time updates are not required for MVP

### Requirement 7: Reservation Authorization
**SHALL** enforce access control on reservation operations.

#### Scenario: Owner can modify own reservation
- **WHEN** Reservation owner updates their own reservation
- **THEN** System allows the modification
- **AND** Changes are persisted

#### Scenario: Non-owner cannot modify reservation
- **WHEN** User A attempts to update User B's reservation
- **THEN** System raises UnauthorizedError
- **AND** The reservation remains unchanged

#### Scenario: Non-owner cannot cancel reservation
- **WHEN** User A attempts to cancel User B's reservation
- **THEN** System raises UnauthorizedError
- **AND** The reservation remains unchanged

#### Scenario: Unauthenticated user cannot create reservation
- **WHEN** Unauthenticated user attempts to create a reservation
- **THEN** System raises AuthenticationError
- **AND** No reservation is created

#### Scenario: Admin can modify any reservation
- **WHEN** Admin user attempts to modify another user's reservation
- **THEN** System allows the modification
- **AND** Changes are persisted

#### Scenario: Admin can cancel any reservation
- **WHEN** Admin user attempts to cancel another user's reservation
- **THEN** System allows the cancellation
- **AND** Reservation status is changed to cancelled

#### Scenario: Admin can view all reservations across users
- **WHEN** Admin user requests a list of all reservations
- **THEN** System returns all reservations regardless of owner
- **AND** Results can be filtered and paginated

#### Scenario: Admin can create reservation for another user
- **WHEN** Admin user creates a reservation specifying another user's ID
- **THEN** System creates the reservation with the specified user as owner
- **AND** The specified user can view and modify their reservation

### Requirement 8: Reservation Input Validation
**SHALL** validate all reservation input data before processing.

#### Scenario: Missing room_id
- **WHEN** User provides null or empty room_id
- **THEN** System displays validation error "room_id is required"
- **AND** No reservation is created

#### Scenario: Missing user_id
- **WHEN** User provides null or empty user_id
- **THEN** System displays validation error "user_id is required"
- **AND** No reservation is created

#### Scenario: Missing start_time
- **WHEN** User provides null or empty start_time
- **THEN** System displays validation error "start_time is required"
- **AND** No reservation is created

#### Scenario: Missing end_time
- **WHEN** User provides null or empty end_time
- **THEN** System displays validation error "end_time is required"
- **AND** No reservation is created

#### Scenario: Invalid datetime format
- **WHEN** User provides malformed datetime string (not ISO 8601 format)
- **THEN** System displays validation error "Invalid date/time format"
- **AND** No reservation is created

#### Scenario: Zero-duration reservation
- **WHEN** User provides start_time equal to end_time
- **THEN** System displays validation error "Reservation duration must be at least 15 minutes"
- **AND** No reservation is created

### Requirement 9: Reservation Business Rules
**SHALL** enforce business constraints on reservation timing and duration.

#### Scenario: Maximum advance booking window
- **WHEN** User attempts to book more than 90 days in the future
- **THEN** System displays "Cannot book more than 90 days in advance"
- **AND** No reservation is created

#### Scenario: Minimum advance booking notice
- **WHEN** User attempts to book less than 1 hour from now
- **THEN** System displays "Must book at least 1 hour in advance"
- **AND** No reservation is created

#### Scenario: Maximum reservation duration
- **WHEN** User attempts to book a reservation longer than 8 hours
- **THEN** System displays "Maximum reservation duration is 8 hours"
- **AND** No reservation is created

#### Scenario: Minimum reservation duration
- **WHEN** User attempts to book a reservation shorter than 15 minutes
- **THEN** System displays "Minimum reservation duration is 15 minutes"
- **AND** No reservation is created

#### Scenario: Outside business hours
- **WHEN** User attempts to book outside 8:00-18:00 on weekdays
- **THEN** System displays "Reservations only allowed between 8:00 and 18:00 on weekdays"
- **AND** No reservation is created

### Requirement 10: Buffer Time Enforcement
**SHALL** enforce configured buffer time between consecutive reservations for the same room.

#### Scenario: Create reservation respecting buffer time from previous booking
- **WHEN** Room has a reservation ending at 10:00 with 15-minute buffer configured
- **AND** User attempts to create reservation starting at 10:10
- **THEN** System displays validation error "Please allow at least 15 minutes between reservations"
- **AND** No reservation is created

#### Scenario: Create reservation respecting buffer time to next booking
- **WHEN** Room has a reservation starting at 11:00 with 15-minute buffer configured
- **AND** User attempts to create reservation ending at 10:55
- **THEN** System displays validation error "Please allow at least 15 minutes between reservations"
- **AND** No reservation is created

#### Scenario: Create reservation with sufficient buffer
- **WHEN** Room has a reservation ending at 10:00 with 15-minute buffer configured
- **AND** User creates reservation starting at 10:15 or later
- **THEN** System creates the reservation successfully
- **AND** Buffer time is enforced

#### Scenario: Update reservation violating buffer time
- **WHEN** User extends reservation end_time into buffer period of next reservation
- **THEN** System displays validation error about buffer time violation
- **AND** Reservation remains unchanged

#### Scenario: Adjacent reservations allowed when buffer time is zero
- **WHEN** Buffer time is configured as 0 minutes
- **AND** User creates back-to-back reservations
- **THEN** System allows the booking without buffer validation

### Requirement 11: Reservation Data Integrity
**SHALL** maintain data consistency across operations and state transitions.

#### Scenario: Cancel already-cancelled reservation
- **WHEN** User attempts to cancel a reservation that is already cancelled
- **THEN** System displays "Reservation is already cancelled"
- **AND** Reservation state remains unchanged

#### Scenario: Update already-cancelled reservation
- **WHEN** User attempts to modify a cancelled reservation
- **THEN** System displays "Cannot modify cancelled reservation"
- **AND** Reservation remains cancelled and unchanged

#### Scenario: Double-booking race condition
- **WHEN** Two users simultaneously submit identical booking requests for same room/time
- **THEN** Exactly one reservation succeeds
- **AND** The other user receives RoomUnavailableError
- **AND** No duplicate or partial reservations exist

#### Scenario: Cancel during concurrent modification
- **WHEN** User A cancels reservation while User B is modifying it
- **THEN** System handles via exclusive lock
- **AND** Only one operation succeeds
- **AND** Other operation receives appropriate error

#### Scenario: List reservations for deleted room
- **WHEN** User requests reservations for a room that has been soft-deleted
- **THEN** System returns only reservations created before deletion
- **AND** No new reservations can be created for deleted room

### Requirement 12: Reservation Error Handling
**SHALL** handle system failures gracefully with proper rollback.

#### Scenario: Database connection lost during transaction
- **WHEN** Database connection fails during reservation creation
- **THEN** System rolls back the transaction completely
- **AND** No partial reservation is created
- **AND** System returns clear error message

#### Scenario: Service timeout during operation
- **WHEN** Reservation operation takes longer than 30 seconds
- **THEN** System cancels the operation
- **AND** Returns timeout error allowing retry
- **AND** No partial data persists

#### Scenario: Invalid reservation state transition
- **WHEN** User attempts invalid state change (e.g., complete a cancelled reservation)
- **THEN** System raises InvalidStateTransitionError
- **AND** Current state remains unchanged

#### Scenario: Reservation notification failure
- **WHEN** Reservation is created successfully but email/notification fails
- **THEN** Reservation persists in database
- **AND** Failure is logged for retry
- **AND** User sees reservation confirmation with note about notification

### Requirement 13: Reservation Extended Validation
**SHALL** protect against malicious or malformed input.

#### Scenario: SQL injection prevention
- **WHEN** User provides SQL injection string in user_id or room_id
- **THEN** System sanitizes input and treats as literal string
- **AND** No SQL is executed
- **AND** Reservation fails validation or uses sanitized value

#### Scenario: XSS prevention in text fields
- **WHEN** User provides script tags or HTML in any text field
- **THEN** System sanitizes and stores as escaped text
- **AND** No scripts execute on display

#### Scenario: Unicode characters handled correctly
- **WHEN** User books a room with Unicode characters in name (e.g., "Pokój A-1")
- **THEN** System stores and retrieves UTF-8 encoded string correctly

#### Scenario: Maximum input length enforced
- **WHEN** User provides user_id longer than 255 characters
- **THEN** System displays validation error "user_id exceeds maximum length"
- **AND** No reservation is created

#### Scenario: Whitespace-only input rejected
- **WHEN** User provides only whitespace characters for required text field
- **THEN** System displays validation error "Field cannot be empty"
- **AND** No reservation is created

### Requirement 14: Reservation User Constraints
**SHALL** prevent users from exceeding booking limits.

#### Scenario: User double-books themselves
- **WHEN** User already has reservation 9:00-10:00 and attempts to book 9:30-10:30
- **THEN** System displays "You have another reservation during this time"
- **AND** No reservation is created

#### Scenario: Maximum daily reservations per user
- **WHEN** User has reached maximum allowed reservations (5) for the day
- **THEN** System displays "Maximum 5 reservations allowed per day"
- **AND** No reservation is created

#### Scenario: Maximum active reservations per user
- **WHEN** User has reached maximum allowed future reservations (20)
- **THEN** System displays "Maximum 20 active reservations allowed"
- **AND** User must cancel existing reservation first

### Requirement 15: Reservation Time Edge Cases
**SHALL** handle unusual time-related scenarios correctly.

#### Scenario: Reservation spanning midnight
- **WHEN** User attempts to book from 23:00 to 02:00 (next day)
- **THEN** System creates single reservation spanning two calendar days
- **OR** System rejects with "Multi-day reservations not allowed" based on configuration

#### Scenario: Reservation on leap day
- **WHEN** User books a room for February 29 during a leap year
- **THEN** System creates reservation successfully
- **AND** Date is stored and retrieved correctly

#### Scenario: Reservation during DST transition
- **WHEN** User books time during daylight saving time transition (ambiguous hour)
- **THEN** System stores time in UTC internally
- **AND** Displays time in user's timezone with clear indication

#### Scenario: Weekend booking restriction
- **WHEN** User attempts to book on Saturday or Sunday
- **THEN** System displays "Reservations not allowed on weekends"
- **OR** System allows booking based on configuration

#### Scenario: Blackout date booking
- **WHEN** User attempts to book on a configured blackout date (e.g., holiday)
- **THEN** System displays "Room not available on this date"
- **AND** Lists the reason (e.g., "Holiday: Christmas Day")

#### Scenario: Timezone-aware booking
- **WHEN** User in timezone A books a room in timezone B
- **THEN** System stores times in UTC
- **AND** Displays times in room's local timezone

#### Scenario: Back-to-back reservations by same user
- **WHEN** User has reservation ending at 10:00 and books another starting at 10:00
- **THEN** System allows the booking
- **AND** Displays both reservations consecutively in user's list

### Requirement 16: Reservation Audit Trail
**SHALL** track all reservation modifications with user and timestamp.

#### Scenario: Track reservation creation user and timestamp
- **WHEN** A user creates a new reservation
- **THEN** The system records the creating user ID and timestamp in the reservation's audit trail

#### Scenario: Track reservation modification user and timestamp
- **WHEN** A user modifies an existing reservation
- **THEN** The system records the modifying user ID, timestamp, and changed fields

#### Scenario: Track reservation cancellation user and timestamp
- **WHEN** A user cancels a reservation
- **THEN** The system records the cancelling user ID and timestamp

#### Scenario: View reservation modification history
- **WHEN** A user requests the modification history of a reservation
- **THEN** The system returns a chronological list of all modifications with user, timestamp, and changed fields

#### Scenario: Audit trail preserved after cancellation
- **WHEN** A reservation is cancelled
- **THEN** The system preserves the complete audit trail including creation and all modifications

### Requirement 17: Repository Time Range Validation
**SHALL** validate that time range parameters are properly ordered when querying reservations by room and time range.

#### Scenario: Repository rejects invalid time range (end before start)
- **WHEN** `find_by_room_and_timerange()` is called with `start_time` after `end_time`
- **THEN** The system raises a `ValueError` with message "Invalid time range: start_time must be before end_time"

#### Scenario: Repository rejects equal start and end times
- **WHEN** `find_by_room_and_timerange()` is called with `start_time` equal to `end_time`
- **THEN** The system raises a `ValueError` with message "Invalid time range: start_time must be before end_time"

#### Scenario: Repository accepts valid time range
- **WHEN** `find_by_room_and_timerange()` is called with valid `start_time` before `end_time`
- **THEN** The system returns matching reservations without error

### Requirement 18: Repository Query Test Coverage
**SHALL** have unit tests covering the repository time range validation.

#### Scenario: Test coverage for invalid time range
- **WHEN** Unit tests are written for `find_by_room_and_timerange()`
- **THEN** Tests verify that `ValueError` is raised for invalid time ranges
- **AND** Tests verify that valid time ranges work correctly

## MODIFIED Requirements

None - This is a new feature implementation.

## REMOVED Requirements

None - This is a new feature implementation.
