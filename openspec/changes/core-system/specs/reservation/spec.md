# Delta for reservation-management

## ADDED Requirements

### Requirement: Reservation Creation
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

### Requirement: Reservation Retrieval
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

### Requirement: Reservation Update
**SHALL** allow users to modify existing reservation time ranges.

#### Scenario: Update reservation time successfully
- **WHEN** An existing reservation and the room is available for new time and user updates start and/or end time
- **THEN** The system updates the reservation and changes are reflected immediately

#### Scenario: Update reservation to conflicting time
- **WHEN** An existing reservation and user updates to a time that conflicts with another reservation
- **THEN** The system raises RoomUnavailableError and the reservation remains unchanged

### Requirement: Reservation Cancellation
**SHALL** allow users to cancel existing reservations.

#### Scenario: Cancel an existing reservation
- **WHEN** An existing confirmed reservation and user requests cancellation
- **THEN** The system marks the reservation as cancelled and the room becomes available for the cancelled time slot

#### Scenario: Cancel non-existent reservation
- **WHEN** No reservation with the specified ID exists and user attempts to cancel
- **THEN** The system raises appropriate error

### Requirement: Reservation Conflict Detection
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

## MODIFIED Requirements

None - This is a new feature implementation.

## REMOVED Requirements

None - This is a new feature implementation.
