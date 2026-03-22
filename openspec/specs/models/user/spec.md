# Delta for User Model

## ADDED Requirements

### Requirement: Role Enum
The system SHALL define a Role enum with Admin and User values.

#### Scenario: Role enum has Admin value
- **WHEN** Role.Admin is accessed
- **THEN** The value is "admin"

#### Scenario: Role enum has User value
- **WHEN** Role.User is accessed
- **THEN** The value is "user"

### Requirement: User Model
The system SHALL provide a User model for authentication and authorization foundation.

#### Scenario: User model has id field
- **WHEN** A User instance is created
- **THEN** It has an id field of type str

#### Scenario: User model has name field
- **WHEN** A User instance is created
- **THEN** It has a name field of type str

#### Scenario: User model has email field
- **WHEN** A User instance is created
- **THEN** It has an email field of type str

#### Scenario: User model has role field
- **WHEN** A User instance is created
- **THEN** It has a role field of type Role

#### Scenario: User model is_active defaults to True
- **WHEN** A User is created without specifying is_active
- **THEN** The is_active field is True

### Requirement: User Validation
The User model SHALL validate required fields.

#### Scenario: User name cannot be empty
- **WHEN** A User is created with empty name
- **THEN** Validation error is raised

#### Scenario: User email must be valid format
- **WHEN** A User is created with invalid email format
- **THEN** Validation error is raised

## MODIFIED Requirements

None - This is a new feature implementation.

## REMOVED Requirements

None - This is a new feature implementation.
