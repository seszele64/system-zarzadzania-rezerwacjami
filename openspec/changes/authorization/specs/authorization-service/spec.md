# Delta for Authorization Service

## ADDED Requirements

### Requirement: AuthorizationService Class
The system SHALL provide an `AuthorizationService` class that centralizes permission checking logic.

#### Scenario: AuthorizationService instantiation
- When: `AuthorizationService` is instantiated with a `UserRepository`
- Then: It stores the repository for later use

#### Scenario: AuthorizationService requires UserRepository
- When: `AuthorizationService` is instantiated without a `UserRepository`
- Then: `TypeError` is raised

### Requirement: is_admin Method
The `AuthorizationService` SHALL provide an `is_admin(user_id: str) -> bool` method to check if a user has the Admin role.

#### Scenario: is_admin returns True for admin user
- When: `is_admin` is called with an admin user's ID
- Then: It returns `True`

#### Scenario: is_admin returns False for regular user
- When: `is_admin` is called with a regular user's ID
- Then: It returns `False`

#### Scenario: is_admin returns False for non-existent user
- When: `is_admin` is called with a non-existent user's ID
- Then: It returns `False`

### Requirement: is_active_user Method
The `AuthorizationService` SHALL provide an `is_active_user(user_id: str) -> bool` method to check if a user exists and is active.

#### Scenario: is_active_user returns True for active user
- When: `is_active_user` is called with an active user's ID
- Then: It returns `True`

#### Scenario: is_active_user returns False for inactive user
- When: `is_active_user` is called with an inactive user's ID
- Then: It returns `False`

#### Scenario: is_active_user returns False for non-existent user
- When: `is_active_user` is called with a non-existent user's ID
- Then: It returns `False`

### Requirement: can_manage_rooms Method
The `AuthorizationService` SHALL provide a `can_manage_rooms(user_id: str) -> bool` method to check if a user can create, update, or delete rooms.

#### Scenario: can_manage_rooms returns True for admin
- When: `can_manage_rooms` is called with an admin user's ID
- Then: It returns `True`

#### Scenario: can_manage_rooms returns False for regular user
- When: `can_manage_rooms` is called with a regular user's ID
- Then: It returns `False`

### Requirement: can_manage_reservation Method
The `AuthorizationService` SHALL provide a `can_manage_reservation(user_id: str, reservation_user_id: str) -> bool` method to check if a user can manage a specific reservation.

#### Scenario: can_manage_reservation returns True for admin
- When: `can_manage_reservation` is called by an admin for any reservation
- Then: It returns `True`

#### Scenario: can_manage_reservation returns True for owner
- When: `can_manage_reservation` is called by the reservation owner
- Then: It returns `True`

#### Scenario: can_manage_reservation returns False for non-owner non-admin
- When: `can_manage_reservation` is called by a user who is neither owner nor admin
- Then: It returns `False`

### Requirement: can_view_reservation Method
The `AuthorizationService` SHALL provide a `can_view_reservation(user_id: str, reservation_user_id: str) -> bool` method to check if a user can view a specific reservation.

#### Scenario: can_view_reservation returns True for admin
- When: `can_view_reservation` is called by an admin for any reservation
- Then: It returns `True`

#### Scenario: can_view_reservation returns True for owner
- When: `can_view_reservation` is called by the reservation owner
- Then: It returns `True`

#### Scenario: can_view_reservation returns False for non-owner non-admin
- When: `can_view_reservation` is called by a user who is neither owner nor admin
- Then: It returns `False`

## MODIFIED Requirements

None - This is a new feature implementation.

## REMOVED Requirements

None - This is a new feature implementation.
