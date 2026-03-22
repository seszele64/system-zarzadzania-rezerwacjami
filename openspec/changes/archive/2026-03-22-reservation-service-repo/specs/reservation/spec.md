# Delta for reservation

## MODIFIED Requirements

### Requirement: ReservationService business rules validation
The system SHALL validate all reservation requests against configured business rules including 90-day advance booking limit, 1-hour minimum notice before booking, 8-hour maximum duration, 15-minute minimum duration, and business hours validation (8:00-18:00 Mon-Fri). If any business rule is violated, the system SHALL raise `InvalidReservationError` with a descriptive message indicating which rule(s) were violated.

#### Scenario: Creating a reservation within business hours with valid notice
- Given: A room exists and user creates a reservation with proper notice (2+ hours) during business hours on a weekday
- When: The reservation request is submitted
- Then: The reservation SHALL be created successfully with status "confirmed"

#### Scenario: Creating a reservation exceeding 90-day advance limit
- Given: User attempts to create a reservation starting 104 days in the future
- When: The reservation request is submitted
- Then: The system SHALL reject the reservation
- And: raise `InvalidReservationError` with message containing "90 days in advance"

#### Scenario: Creating a reservation with less than 1-hour notice
- Given: User attempts to create a reservation starting in 30 minutes
- When: The reservation request is submitted
- Then: The system SHALL reject the reservation
- And: raise `InvalidReservationError` with message containing "1 hour"

#### Scenario: Creating a reservation exceeding 8-hour maximum duration
- Given: User attempts to create a 9-hour reservation
- When: The reservation request is submitted
- Then: The system SHALL reject the reservation
- And: raise `InvalidReservationError` with message containing "8 hours"

#### Scenario: Creating a reservation shorter than 15-minute minimum duration
- Given: User attempts to create a 10-minute reservation
- When: The reservation request is submitted
- Then: The system SHALL reject the reservation
- And: raise `InvalidReservationError` with message containing "15 minutes"

#### Scenario: Creating a reservation on weekend (outside business hours)
- Given: User attempts to create a reservation for Saturday
- When: The reservation request is submitted
- Then: The system SHALL reject the reservation
- And: raise `InvalidReservationError` with message containing "weekdays"

#### Scenario: Creating a reservation starting after business hours end
- Given: User attempts to create a reservation from 18:30 to 19:30 on Monday
- When: The reservation request is submitted
- Then: The system SHALL reject the reservation
- And: raise `InvalidReservationError` with message containing "8:00 and 18:00"

### Requirement: ReservationService audit trail tracking
The system SHALL accept optional `created_by` and `updated_by` parameters. When provided, the system SHALL set the corresponding audit fields on the reservation.

#### Scenario: Creating a reservation with created_by user ID
- Given: User creates a reservation with created_by="user-123"
- When: The reservation request is submitted
- Then: The reservation.created_by SHALL be "user-123"

#### Scenario: Creating a reservation without created_by user ID
- Given: User creates a reservation without providing created_by
- When: The reservation request is submitted
- Then: The reservation.created_by SHALL be None

#### Scenario: Cancelling a reservation with updated_by user ID
- Given: User calls cancel_reservation("res-001", updated_by="user-456")
- When: The cancellation request is submitted
- Then: The reservation status SHALL be "cancelled"
- And: reservation.updated_by SHALL be "user-456"

#### Scenario: Cancelling a reservation without updated_by user ID
- Given: User calls cancel_reservation("res-001") without updated_by
- When: The cancellation request is submitted
- Then: The reservation status SHALL be "cancelled"
- And: reservation.updated_by SHALL be None

### Requirement: ReservationService pagination support
The system SHALL provide paginated methods to retrieve reservations efficiently.

#### Scenario: Retrieving first page of reservations
- Given: User calls get_all_reservations_paginated(page=1, page_size=10) with 50 total reservations
- When: The pagination request is submitted
- Then: The result SHALL contain 10 items
- And: result.total SHALL be 50
- And: result.total_pages SHALL be 5

#### Scenario: Retrieving paginated reservations for a specific user
- Given: User calls get_reservations_by_user_paginated("user-001", page=1, page_size=5)
- And: user-001 has 15 reservations
- When: The pagination request is submitted
- Then: The result SHALL contain 5 items
- And: all items SHALL belong to user-001
- And: result.total SHALL be 15

#### Scenario: Retrieving empty page for user with no reservations
- Given: User calls get_reservations_by_user_paginated("user-999", page=1, page_size=10)
- And: user-999 has no reservations
- When: The pagination request is submitted
- Then: The result SHALL contain 0 items
- And: result.total SHALL be 0

## ADDED Requirements

None - This change only modifies existing functionality.

## REMOVED Requirements

None - This change only modifies and adds functionality.
