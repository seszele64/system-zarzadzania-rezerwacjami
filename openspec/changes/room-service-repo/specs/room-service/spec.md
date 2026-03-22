# Delta for services/room-service

## ADDED Requirements

### Requirement: Room Deletion Prevention with Active Reservations

The `RoomService.delete_room` method SHALL check for active reservations before allowing a room to be deleted, and SHALL raise `RoomHasActiveReservationsError` if any confirmed reservations exist for the room.

#### Scenario: Successfully delete a room with no reservations
- **Given** a room with ID "room-001" exists
- **And** there are no reservations for "room-001"
- **When** `delete_room("room-001")` is called
- **Then** the room status SHALL be set to INACTIVE
- **And** the method SHALL return `True`

#### Scenario: Prevent deletion of room with active reservation
- **Given** a room with ID "room-001" exists
- **And** there is a confirmed reservation for "room-001" with end_time in the future
- **When** `delete_room("room-001")` is called
- **Then** the room SHALL NOT be modified
- **And** `RoomHasActiveReservationsError` SHALL be raised with message containing "room-001"

#### Scenario: Allow deletion of room with only past reservations
- **Given** a room with ID "room-001" exists
- **And** all reservations for "room-001" have end_time in the past
- **When** `delete_room("room-001")` is called
- **Then** the room status SHALL be set to INACTIVE
- **And** the method SHALL return `True`

### Requirement: Audit Trail - Created By Tracking

The `RoomService.create_room` method SHALL accept an optional `created_by` parameter and SHALL store it in the room's `created_by` field.

#### Scenario: Create room with audit user ID
- **Given** valid room creation parameters (name="Conference A", capacity=10, location="Floor 1")
- **When** `create_room(name="Conference A", capacity=10, location="Floor 1", created_by="user-123")` is called
- **Then** the created room SHALL have `created_by` set to "user-123"
- **And** the room SHALL be saved to the repository

#### Scenario: Create room without audit user ID
- **Given** valid room creation parameters (name="Conference B", capacity=8, location="Floor 2")
- **When** `create_room(name="Conference B", capacity=8, location="Floor 2")` is called
- **Then** the created room SHALL have `created_by` set to `None`
- **And** the room SHALL be saved to the repository

### Requirement: Audit Trail - Updated By Tracking

The `RoomService.update_room` method SHALL accept an optional `updated_by` parameter and SHALL store it in the room's `updated_by` field.

#### Scenario: Update room with audit user ID
- **Given** a room with ID "room-001" exists with name="Old Name"
- **When** `update_room("room-001", name="New Name", updated_by="user-456")` is called
- **Then** the updated room SHALL have `updated_by` set to "user-456"
- **And** the room SHALL be saved to the repository

#### Scenario: Update room without audit user ID
- **Given** a room with ID "room-001" exists with name="Old Name"
- **When** `update_room("room-001", name="New Name")` is called
- **Then** the updated room SHALL have `updated_by` set to `None`
- **And** the room SHALL be saved to the repository

### Requirement: Duplicate Room Name Validation on Create

The `RoomService.create_room` method SHALL validate that the room name is unique (case-insensitive) before creation, and SHALL raise `DuplicateRoomNameError` if a duplicate exists.

#### Scenario: Prevent creation of room with duplicate name
- **Given** a room with name "Conference Room A" already exists
- **When** `create_room(name="Conference Room A", capacity=10, location="Floor 1")` is called
- **Then** `DuplicateRoomNameError` SHALL be raised
- **And** no new room SHALL be created

#### Scenario: Prevent creation of room with case-insensitive duplicate name
- **Given** a room with name "Conference Room A" already exists
- **When** `create_room(name="conference room a", capacity=10, location="Floor 2")` is called
- **Then** `DuplicateRoomNameError` SHALL be raised
- **And** no new room SHALL be created

#### Scenario: Allow creation of room with unique name
- **Given** no room with name "Unique Room" exists
- **When** `create_room(name="Unique Room", capacity=5, location="Floor 3")` is called
- **Then** the room SHALL be created successfully
- **And** the method SHALL return the created room

### Requirement: Duplicate Room Name Validation on Update

The `RoomService.update_room` method SHALL validate that the room name is unique (case-insensitive), excluding the current room, before updating, and SHALL raise `DuplicateRoomNameError` if a duplicate exists.

#### Scenario: Prevent update with duplicate name
- **Given** a room with ID "room-001" and name "Conference A" exists
- **And** another room with name "Conference B" exists
- **When** `update_room("room-001", name="Conference B")` is called
- **Then** `DuplicateRoomNameError` SHALL be raised
- **And** the room name SHALL NOT be modified

#### Scenario: Allow update with same name (different case)
- **Given** a room with ID "room-001" and name "Conference A" exists
- **When** `update_room("room-001", name="CONFERENCE A")` is called
- **Then** `DuplicateRoomNameError` SHALL be raised (same name, different case)

#### Scenario: Allow update with unique name
- **Given** a room with ID "room-001" and name "Conference A" exists
- **And** no room with name "Unique Name" exists
- **When** `update_room("room-001", name="Unique Name")` is called
- **Then** the room name SHALL be updated to "Unique Name"

### Requirement: New Exception Classes

The system SHALL provide `RoomHasActiveReservationsError` and `DuplicateRoomNameError` exception classes for detailed error handling.

#### Scenario: RoomHasActiveReservationsError is raised
- **Given** a room with active reservations exists
- **When** attempting to delete the room
- **Then** `RoomHasActiveReservationsError` SHALL be raised
- **And** the exception SHALL have a message indicating the room ID

#### Scenario: DuplicateRoomNameError is raised
- **Given** attempting to create a room with a duplicate name
- **When** the creation fails validation
- **Then** `DuplicateRoomNameError` SHALL be raised
- **And** the exception SHALL have a message indicating the conflicting name

## MODIFIED Requirements

None - This change adds new functionality only.

## REMOVED Requirements

None - This change does not remove any existing functionality.
