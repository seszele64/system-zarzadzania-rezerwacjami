# Delta for Room Service Authorization

## ADDED Requirements

### Requirement: RoomService requires current_user_id for create_room
The `RoomService.create_room` method SHALL require `current_user_id: str` as the first parameter after self.

#### Scenario: create_room accepts current_user_id parameter
- When: `create_room` is called with `current_user_id` as first argument
- Then: The method processes the request

#### Scenario: create_room rejects call without current_user_id
- When: `create_room` is called without `current_user_id`
- Then: `TypeError` is raised due to missing required argument

### Requirement: RoomService.create_room requires admin role
The `RoomService.create_room` method SHALL only allow users with the Admin role to create rooms.

#### Scenario: Admin can create room
- When: `create_room` is called by an admin user
- Then: The room is created successfully

#### Scenario: Non-admin cannot create room
- When: `create_room` is called by a non-admin user
- Then: `ForbiddenError` is raised

### Requirement: RoomService requires current_user_id for update_room
The `RoomService.update_room` method SHALL require `current_user_id: str` as the first parameter after self.

#### Scenario: update_room accepts current_user_id parameter
- When: `update_room` is called with `current_user_id` as first argument
- Then: The method processes the request

#### Scenario: update_room rejects call without current_user_id
- When: `update_room` is called without `current_user_id`
- Then: `TypeError` is raised due to missing required argument

### Requirement: RoomService.update_room requires admin role
The `RoomService.update_room` method SHALL only allow users with the Admin role to update rooms.

#### Scenario: Admin can update room
- When: `update_room` is called by an admin user
- Then: The room is updated successfully

#### Scenario: Non-admin cannot update room
- When: `update_room` is called by a non-admin user
- Then: `ForbiddenError` is raised

### Requirement: RoomService requires current_user_id for delete_room
The `RoomService.delete_room` method SHALL require `current_user_id: str` as the first parameter.

#### Scenario: delete_room accepts current_user_id parameter
- When: `delete_room` is called with `current_user_id` as first argument
- Then: The method processes the request

#### Scenario: delete_room rejects call without current_user_id
- When: `delete_room` is called without `current_user_id`
- Then: `TypeError` is raised due to missing required argument

### Requirement: RoomService.delete_room requires admin role
The `RoomService.delete_room` method SHALL only allow users with the Admin role to delete rooms.

#### Scenario: Admin can delete room
- When: `delete_room` is called by an admin user
- Then: The room is deleted successfully (soft delete)

#### Scenario: Non-admin cannot delete room
- When: `delete_room` is called by a non-admin user
- Then: `ForbiddenError` is raised

### Requirement: RoomService read operations remain unauthenticated
The `RoomService.get_room` and `RoomService.get_all_rooms` methods SHALL NOT require authentication.

#### Scenario: get_room works without current_user_id
- When: `get_room` is called by anyone
- Then: The room is returned if found

#### Scenario: get_all_rooms works without current_user_id
- When: `get_all_rooms` is called by anyone
- Then: The list of rooms is returned

## MODIFIED Requirements

None - This is a new feature implementation.

## REMOVED Requirements

None - This is a new feature implementation.
