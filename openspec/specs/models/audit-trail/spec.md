# Delta for Audit Trail

## ADDED Requirements

### Requirement: Audit Fields Mixin
The system SHALL provide an AuditFields mixin to provide audit trail fields consistently.

#### Scenario: AuditFields mixin provides created_by field
- **WHEN** AuditFields mixin is examined
- **THEN** It has created_by field of type str | None
- **AND** Default value is None

#### Scenario: AuditFields mixin provides updated_by field
- **WHEN** AuditFields mixin is examined
- **THEN** It has updated_by field of type str | None
- **AND** Default value is None

#### Scenario: AuditFields mixin validates empty user IDs
- **WHEN** AuditFields is created with created_by=""
- **THEN** Validation error is raised

#### Scenario: AuditFields mixin validates whitespace-only user IDs
- **WHEN** AuditFields is created with updated_by="   "
- **THEN** Validation error is raised

### Requirement: Audit Trail Fields on Room via Mixin
Room model SHALL inherit audit trail fields from AuditFields mixin.

#### Scenario: Room inherits created_by from AuditFields
- **WHEN** A new Room is created without specifying created_by
- **THEN** The created_by field is None (inherited from mixin)

#### Scenario: Room inherits updated_by from AuditFields
- **WHEN** A new Room is created without specifying updated_by
- **THEN** The updated_by field is None (inherited from mixin)

#### Scenario: Room created_by can be set
- **WHEN** A Room is created with created_by="user-123"
- **THEN** The room.created_by equals "user-123"

#### Scenario: Room updated_by can be set
- **WHEN** A Room is created with updated_by="user-456"
- **THEN** The room.updated_by equals "user-456"

#### Scenario: Room has no foreign key constraint on audit fields
- **WHEN** Room model is examined
- **THEN** created_by has no foreign_key constraint
- **AND** updated_by has no foreign_key constraint

### Requirement: Audit Trail Fields on Reservation via Mixin
Reservation model SHALL inherit audit trail fields from AuditFields mixin.

#### Scenario: Reservation inherits created_by from AuditFields
- **WHEN** A new Reservation is created without specifying created_by
- **THEN** The created_by field is None (inherited from mixin)

#### Scenario: Reservation inherits updated_by from AuditFields
- **WHEN** A new Reservation is created without specifying updated_by
- **THEN** The updated_by field is None (inherited from mixin)

#### Scenario: Reservation created_by can be set
- **WHEN** A Reservation is created with created_by="user-123"
- **THEN** The reservation.created_by equals "user-123"

#### Scenario: Reservation updated_by can be set
- **WHEN** a Reservation is created with updated_by="user-456"
- **THEN** The reservation.updated_by equals "user-456"

#### Scenario: Reservation has no foreign key constraint on audit fields
- **WHEN** Reservation model is examined
- **THEN** created_by has no foreign_key constraint
- **AND** updated_by has no foreign_key constraint

## MODIFIED Requirements

None - This is a new feature implementation.

## REMOVED Requirements

None - This is a new feature implementation.