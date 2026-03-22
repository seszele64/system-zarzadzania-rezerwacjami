# Delta for repositories/reservation-repository

## ADDED Requirements

### Requirement: Check for Active Reservations by Room

The `ReservationRepository.has_active_reservations` method SHALL return `True` if there exists at least one confirmed reservation for the given room with an end time in the future, and SHALL return `False` otherwise.

#### Scenario: Room has active confirmed reservation
- **Given** a confirmed reservation for "room-001" with end_time in the future
- **When** `has_active_reservations("room-001")` is called
- **Then** the method SHALL return `True`

#### Scenario: Room has only past reservations
- **Given** all reservations for "room-001" have end_time in the past
- **When** `has_active_reservations("room-001")` is called
- **Then** the method SHALL return `False`

#### Scenario: Room has cancelled reservations only
- **Given** reservations for "room-001" exist but all are cancelled
- **When** `has_active_reservations("room-001")` is called
- **Then** the method SHALL return `False`

#### Scenario: Room has no reservations at all
- **Given** no reservations for "room-001" exist
- **When** `has_active_reservations("room-001")` is called
- **Then** the method SHALL return `False`

#### Scenario: Room has reservation ending exactly now (boundary)
- **Given** a confirmed reservation for "room-001" with end_time equal to current time
- **When** `has_active_reservations("room-001")` is called
- **Then** the method SHALL return `False` (reservation has ended)

#### Scenario: Room has reservation starting in future but not yet ended
- **Given** a confirmed reservation for "room-001" with start_time in the future and end_time further in the future
- **When** `has_active_reservations("room-001")` is called
- **Then** the method SHALL return `True`

## MODIFIED Requirements

### Requirement: find_by_room_id includes status filter

The `ReservationRepository.find_by_room_id` method with `active_only=True` SHALL only return reservations with status "confirmed".

#### Scenario: Find active reservations for room
- **Given** a room "room-001" has 2 confirmed and 1 cancelled reservation
- **When** `find_by_room_id("room-001", active_only=True)` is called
- **Then** exactly 2 reservations SHALL be returned
- **And** all returned reservations SHALL have status "confirmed"

#### Scenario: Find all reservations for room
- **Given** a room "room-001" has 2 confirmed and 1 cancelled reservation
- **When** `find_by_room_id("room-001", active_only=False)` is called
- **Then** exactly 3 reservations SHALL be returned

## REMOVED Requirements

None - This change does not remove any existing functionality.
