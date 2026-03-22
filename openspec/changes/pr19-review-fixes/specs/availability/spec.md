# Delta for availability-checking (PR #19 Review Fixes)

## ADDED Requirements

### Requirement: Service Layer Availability Check
**SHALL** provide a service layer method for checking room availability that enforces proper architecture.

#### Scenario: Check availability through service layer
- **WHEN** UI layer needs to check room availability
- **THEN** The UI MUST use `ReservationService.check_room_availability()` method
- **AND** The UI MUST NOT directly instantiate or use `SQLiteReservationRepository`

#### Scenario: Service layer validates room existence
- **WHEN** `check_room_availability()` is called with a non-existent room ID
- **THEN** The system raises `RoomNotFoundError`

#### Scenario: Service layer validates time range
- **WHEN** `check_room_availability()` is called with `start_time >= end_time`
- **THEN** The system raises `ValueError`

#### Scenario: Service returns availability correctly
- **WHEN** `check_room_availability()` is called with valid room and time range
- **THEN** The system returns `True` if no overlapping confirmed reservations exist
- **AND** The system returns `False` if overlapping confirmed reservations exist

### Requirement: UI Must Use Service Layer
**SHALL** enforce that UI layer accesses availability only through the service layer, not direct repository access.

#### Scenario: Availability page uses service layer
- **WHEN** User navigates to the availability checking page
- **THEN** All availability checks go through `ReservationService`
- **AND** No direct `SQLiteReservationRepository` instantiation occurs in UI code

#### Scenario: Service provides conflict information
- **WHEN** UI needs to display conflicting reservations
- **THEN** UI MUST use `ReservationService.find_conflicts()` method
- **AND** UI MUST NOT directly call `reservation_repo.find_by_room_and_timerange()`

### Requirement: Service Layer Test Coverage
**SHALL** have unit tests for service layer availability check methods.

#### Scenario: Test coverage for check_room_availability
- **WHEN** Unit tests are written for `ReservationService.check_room_availability()`
- **THEN** Tests verify correct return values for available/unavailable rooms
- **AND** Tests verify error handling for invalid inputs

#### Scenario: Test coverage for find_conflicts
- **WHEN** Unit tests are written for `ReservationService.find_conflicts()`
- **THEN** Tests verify correct list of overlapping reservations is returned

## MODIFIED Requirements

None - These are new requirements added by this change.

## REMOVED Requirements

None - No requirements are being removed.
