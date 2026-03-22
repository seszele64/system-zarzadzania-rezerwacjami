# Delta for Reservation Service Authorization

## ADDED Requirements

### Requirement: ReservationService requires current_user_id for create_reservation
The `ReservationService.create_reservation` method SHALL require `current_user_id: str` as the first parameter after self.

#### Scenario: create_reservation accepts current_user_id parameter
- When: `create_reservation` is called with `current_user_id` as first argument
- Then: The method processes the request

#### Scenario: create_reservation rejects call without current_user_id
- When: `create_reservation` is called without `current_user_id`
- Then: `TypeError` is raised due to missing required argument

### Requirement: ReservationService.create_reservation requires authenticated user
The `ReservationService.create_reservation` method SHALL only allow authenticated users to create reservations.

#### Scenario: Authenticated user can create reservation
- When: `create_reservation` is called by an authenticated user
- Then: The reservation is created successfully

#### Scenario: Non-authenticated user cannot create reservation
- When: `create_reservation` is called with invalid or inactive user_id
- Then: `UnauthorizedError` is raised

### Requirement: ReservationService requires current_user_id for cancel_reservation
The `ReservationService.cancel_reservation` method SHALL require `current_user_id: str` as the first parameter.

#### Scenario: cancel_reservation accepts current_user_id parameter
- When: `cancel_reservation` is called with `current_user_id` as first argument
- Then: The method processes the request

#### Scenario: cancel_reservation rejects call without current_user_id
- When: `cancel_reservation` is called without `current_user_id`
- Then: `TypeError` is raised due to missing required argument

### Requirement: ReservationService.cancel_reservation requires owner or admin
The `ReservationService.cancel_reservation` method SHALL only allow the reservation owner or an admin to cancel a reservation.

#### Scenario: Owner can cancel own reservation
- When: `cancel_reservation` is called by the reservation owner
- Then: The reservation is cancelled successfully

#### Scenario: Admin can cancel any reservation
- When: `cancel_reservation` is called by an admin user
- Then: The reservation is cancelled successfully

#### Scenario: Non-owner non-admin cannot cancel reservation
- When: `cancel_reservation` is called by a user who is neither owner nor admin
- Then: `ForbiddenError` is raised

### Requirement: ReservationService requires current_user_id for get_reservation
The `ReservationService.get_reservation` method SHALL require `current_user_id: str` as the first parameter.

#### Scenario: get_reservation accepts current_user_id parameter
- When: `get_reservation` is called with `current_user_id` as first argument
- Then: The method processes the request

#### Scenario: get_reservation rejects call without current_user_id
- When: `get_reservation` is called without `current_user_id`
- Then: `TypeError` is raised due to missing required argument

### Requirement: ReservationService.get_reservation filters by ownership
The `ReservationService.get_reservation` method SHALL return the reservation only if the user owns it or is an admin.

#### Scenario: Owner can view own reservation
- When: `get_reservation` is called by the reservation owner
- Then: The reservation is returned

#### Scenario: Admin can view any reservation
- When: `get_reservation` is called by an admin user
- Then: The reservation is returned

#### Scenario: Non-owner non-admin cannot view reservation
- When: `get_reservation` is called by a user who is neither owner nor admin
- Then: `ForbiddenError` is raised

### Requirement: ReservationService requires current_user_id for get_all_reservations
The `ReservationService.get_all_reservations` method SHALL require `current_user_id: str` as the first parameter.

#### Scenario: get_all_reservations accepts current_user_id parameter
- When: `get_all_reservations` is called with `current_user_id` as first argument
- Then: The method processes the request

### Requirement: ReservationService.get_all_reservations filters by ownership
The `ReservationService.get_all_reservations` method SHALL return all reservations for admins, but only the user's own reservations for regular users.

#### Scenario: Admin sees all reservations
- When: `get_all_reservations` is called by an admin user
- Then: All reservations are returned

#### Scenario: Regular user sees only own reservations
- When: `get_all_reservations` is called by a regular user
- Then: Only that user's reservations are returned

## MODIFIED Requirements

None - This is a new feature implementation.

## REMOVED Requirements

None - This is a new feature implementation.
