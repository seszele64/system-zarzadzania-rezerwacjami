# Delta for Authorization Exceptions

## ADDED Requirements

### Requirement: Authentication Error Base Class
The system SHALL define a base exception class for authentication-related errors.

#### Scenario: AuthenticationError base class exists
- **WHEN** AuthenticationError is accessed
- **THEN** It is a subclass of Exception
- **AND** It is NOT a subclass of ReservationError

### Requirement: Unauthorized Error
The system SHALL provide UnauthorizedError for unauthenticated access attempts.

#### Scenario: UnauthorizedError is AuthenticationError subclass
- **WHEN** UnauthorizedError is raised
- **THEN** It can be caught as AuthenticationError

#### Scenario: UnauthorizedError represents 401 scenario
- **WHEN** User session expires
- **THEN** UnauthorizedError is raised with appropriate message

### Requirement: Forbidden Error
The system SHALL provide ForbiddenError for permission violations.

#### Scenario: ForbiddenError is AuthenticationError subclass
- **WHEN** ForbiddenError is raised
- **THEN** It can be caught as AuthenticationError

#### Scenario: ForbiddenError represents 403 scenario
- **WHEN** Authenticated user lacks required role
- **THEN** ForbiddenError is raised with appropriate message

## MODIFIED Requirements

None - This is a new feature implementation.

## REMOVED Requirements

None - This is a new feature implementation.