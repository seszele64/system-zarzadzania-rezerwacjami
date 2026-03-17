# Delta for availability-checking

## ADDED Requirements

### Requirement: Single Room Availability Check
**SHALL** check if a specific room is available for a given date/time range.

#### Scenario: Check availability for available room
- **WHEN** A room with no overlapping reservations for the requested time and user checks availability for that room and time range
- **THEN** The system returns available status

#### Scenario: Check availability for booked room
- **WHEN** A room with an existing reservation overlapping the requested time and user checks availability for that room and time range
- **THEN** The system returns unavailable status and provides details of the conflicting reservation

### Requirement: List Available Rooms
**SHALL** provide a list of rooms available for a specific date and time range.

#### Scenario: Find available rooms for time slot
- **WHEN** Multiple rooms exist in the system and user requests available rooms for a specific time
- **THEN** The system returns only rooms without conflicts and each room includes its basic details (name, capacity, location)

#### Scenario: No rooms available for time slot
- **WHEN** All rooms are booked for the requested time and user requests available rooms
- **THEN** The system returns an empty list and optionally indicates no availability

### Requirement: Room Availability by Date
**SHALL** show available time slots for a room on a specific date.

#### Scenario: Get daily availability for room
- **WHEN** A room with existing reservations on a specific date and user requests daily availability view
- **THEN** The system returns time slots with booked/free status and shows start/end times of each booking

#### Scenario: Get availability for date with no reservations
- **WHEN** A room with no reservations on a specific date and user requests daily availability view
- **THEN** The system returns the entire day as available and indicates no bookings exist

### Requirement: Filter Rooms by Capacity
**SHALL** filter available rooms by minimum required capacity.

#### Scenario: Filter available rooms by capacity
- **WHEN** Multiple rooms with different capacities exist and user requests available rooms with minimum capacity of N
- **THEN** The system returns only rooms with capacity >= N and rooms are marked as available for the requested time

#### Scenario: No rooms meet capacity requirement
- **WHEN** All rooms have capacity less than requested and user requests rooms with high minimum capacity
- **THEN** The system returns an empty list and indicates no rooms meet the criteria

### Requirement: Filter Rooms by Amenities
**SHALL** filter available rooms by required amenities.

#### Scenario: Filter by single amenity
- **WHEN** Rooms with various amenities exist and user requests rooms with projector
- **THEN** The system returns only rooms with projector amenity and rooms are marked as available for the requested time

#### Scenario: Filter by multiple amenities
- **WHEN** Rooms with various amenities exist and user requests rooms with projector AND whiteboard
- **THEN** The system returns only rooms with both amenities and rooms are marked as available for the requested time

### Requirement: Combined Filtering
**SHALL** support filtering by multiple criteria simultaneously (capacity, amenities, availability).

#### Scenario: Filter by capacity and amenities
- **WHEN** Multiple rooms with various capacities and amenities exist and user requests rooms with min capacity 10 AND projector
- **THEN** The system returns rooms meeting all criteria and rooms are available for the requested time

#### Scenario: Filter with no matching results
- **WHEN** No rooms match the combined criteria and user applies strict filtering
- **THEN** The system returns empty list and clearly indicates no matching rooms

### Concurrency Considerations

#### Scenario: Availability may be stale
- **WHEN** User views availability for a room
- **AND** Another user books that room before the first user submits
- **THEN** The first user's displayed availability is stale
- **AND** The first user will receive RoomUnavailableError on submission
- **AND** This is expected behavior - availability checks are a point-in-time snapshot

#### Scenario: User notified of conflict
- **WHEN** User submits a reservation based on stale availability data
- **THEN** The system detects the conflict during creation
- **AND** Returns clear error: "This room was just booked by another user. Please refresh availability."

## MODIFIED Requirements

None - This is a new feature implementation.

## REMOVED Requirements

None - This is a new feature implementation.
