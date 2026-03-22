# Delta for Authorization Decorators

## ADDED Requirements

### Requirement: AuthorizationError Base Exception
The system SHALL define a base exception class `AuthorizationError` for authorization-related errors.

#### Scenario: AuthorizationError is ReservationError subclass
- When: `AuthorizationError` is accessed
- Then: It is a subclass of `ReservationError`

#### Scenario: AuthorizationError can be caught
- When: `AuthorizationError` is raised
- Then: It can be caught with `except AuthorizationError`

### Requirement: UnauthorizedError Exception
The system SHALL define an `UnauthorizedError` exception for unauthenticated access attempts.

#### Scenario: UnauthorizedError is AuthorizationError subclass
- When: `UnauthorizedError` is raised
- Then: It can be caught as `AuthorizationError`

#### Scenario: UnauthorizedError has descriptive message
- When: `UnauthorizedError` is raised
- Then: It includes a message indicating authentication is required

### Requirement: ForbiddenError Exception
The system SHALL define a `ForbiddenError` exception for authenticated but unauthorized access attempts.

#### Scenario: ForbiddenError is AuthorizationError subclass
- When: `ForbiddenError` is raised
- Then: It can be caught as `AuthorizationError`

#### Scenario: ForbiddenError has descriptive message
- When: `ForbiddenError` is raised
- Then: It includes a message indicating the user lacks required permissions

### Requirement: require_admin Decorator
The system SHALL provide a `require_admin` decorator that restricts access to admin users.

#### Scenario: require_admin allows admin user
- When: A method decorated with `@require_admin` is called by an admin user
- Then: The method executes normally and returns result

#### Scenario: require_admin blocks non-admin user
- When: A method decorated with `@require_admin` is called by a non-admin user
- Then: `ForbiddenError` is raised with appropriate message

#### Scenario: require_admin requires current_user_id parameter
- When: A method decorated with `@require_admin` is called without current_user_id
- Then: `UnauthorizedError` is raised

### Requirement: require_auth Decorator
The system SHALL provide a `require_auth` decorator that restricts access to authenticated users.

#### Scenario: require_auth allows authenticated active user
- When: A method decorated with `@require_auth` is called by an authenticated active user
- Then: The method executes normally and returns result

#### Scenario: require_auth blocks inactive user
- When: A method decorated with `@require_auth` is called by an inactive user
- Then: `UnauthorizedError` is raised indicating user is inactive

#### Scenario: require_auth blocks non-existent user
- When: A method decorated with `@require_auth` is called with non-existent user_id
- Then: `UnauthorizedError` is raised indicating user not found or inactive

### Requirement: require_owner_or_admin Decorator
The system SHALL provide a `require_owner_or_admin` decorator that restricts access to resource owners or admins.

#### Scenario: require_owner_or_admin allows resource owner
- When: A method decorated with `@require_owner_or_admin` is called by the resource owner
- Then: The method executes normally and returns result

#### Scenario: require_owner_or_admin allows admin user
- When: A method decorated with `@require_owner_or_admin` is called by an admin user
- Then: The method executes normally and returns result

#### Scenario: require_owner_or_admin blocks non-owner non-admin
- When: A method decorated with `@require_owner_or_admin` is called by a non-owner, non-admin user
- Then: `ForbiddenError` is raised

## MODIFIED Requirements

None - This is a new feature implementation.

## REMOVED Requirements

None - This is a new feature implementation.
