# Delta for repositories/room-repository

## ADDED Requirements

### Requirement: Case-Insensitive Room Name Existence Check

The `RoomRepository.exists_by_name` method SHALL check for room name existence using case-insensitive comparison and SHALL allow excluding a specific room ID from the check.

#### Scenario: Check existence of exact name match
- **Given** a room with name "Conference Room A" exists
- **When** `exists_by_name("Conference Room A")` is called
- **Then** the method SHALL return `True`

#### Scenario: Check existence with case-insensitive match
- **Given** a room with name "Conference Room A" exists
- **When** `exists_by_name("conference room a")` is called
- **Then** the method SHALL return `True`
- **And** `exists_by_name("CONFERENCE ROOM A")` SHALL also return `True`

#### Scenario: Check existence when name does not exist
- **Given** no room with name "Nonexistent Room" exists
- **When** `exists_by_name("Nonexistent Room")` is called
- **Then** the method SHALL return `False`

#### Scenario: Check existence with exclude_id for update validation
- **Given** a room with ID "room-001" and name "Conference A" exists
- **And** another room with ID "room-002" and name "Conference B" exists
- **When** `exists_by_name("Conference A", exclude_id="room-001")` is called
- **Then** the method SHALL return `False` (current room is excluded)
- **And** `exists_by_name("Conference B", exclude_id="room-001")` SHALL return `True`

#### Scenario: Case-insensitive check with exclude_id
- **Given** a room with ID "room-001" and name "Conference A" exists
- **When** `exists_by_name("CONFERENCE A", exclude_id="room-001")` is called
- **Then** the method SHALL return `False` (same room, different case, excluded)

## MODIFIED Requirements

### Requirement: get_by_name performs case-insensitive lookup

The `RoomRepository.get_by_name` method's implementation in `SQLiteRoomRepository` SHALL perform case-insensitive name lookup using the `LOWER()` SQL function.

#### Scenario: Find room with exact name match
- **Given** a room with name "Conference Room A" exists
- **When** `get_by_name("Conference Room A")` is called
- **Then** the room SHALL be returned

#### Scenario: Find room with different case
- **Given** a room with name "Conference Room A" exists
- **When** `get_by_name("conference room a")` is called
- **Then** the room SHALL be returned
- **And** `get_by_name("CONFERENCE ROOM A")` SHALL also return the room

#### Scenario: Room not found with different case
- **Given** no room with name "Other Room" exists
- **When** `get_by_name("other room")` is called
- **Then** `None` SHALL be returned

## REMOVED Requirements

None - This change does not remove any existing functionality.
