# Delta for Business Rules Validator

## ADDED Requirements

### Requirement: Business Rules Validator Class
The system SHALL provide a BusinessRulesValidator class for validating reservation constraints.

#### Scenario: Validator can check 90-day advance rule
- **WHEN** BusinessRulesValidator checks a reservation 91 days in advance
- **THEN** It returns an error "Cannot book more than 90 days in advance"

#### Scenario: Validator allows within 90-day advance
- **WHEN** BusinessRulesValidator checks a reservation 90 days in advance
- **THEN** It returns no error for this rule

#### Scenario: Validator can check 1-hour notice rule
- **WHEN** BusinessRulesValidator checks a reservation starting in 30 minutes
- **THEN** It returns an error "Must book at least 1 hour in advance"

#### Scenario: Validator allows 1-hour notice
- **WHEN** BusinessRulesValidator checks a reservation starting in 2 hours
- **THEN** It returns no error for this rule

#### Scenario: Validator can check 8-hour maximum duration
- **WHEN** BusinessRulesValidator checks a reservation lasting 9 hours
- **THEN** It returns an error "Maximum reservation duration is 8 hours"

#### Scenario: Validator allows 8-hour duration
- **WHEN** BusinessRulesValidator checks a reservation lasting 8 hours
- **THEN** It returns no error for this rule

#### Scenario: Validator can check 15-minute minimum duration
- **WHEN** BusinessRulesValidator checks a reservation lasting 10 minutes
- **THEN** It returns an error "Minimum reservation duration is 15 minutes"

#### Scenario: Validator allows 15-minute duration
- **WHEN** BusinessRulesValidator checks a reservation lasting 15 minutes
- **THEN** It returns no error for this rule

#### Scenario: Validator can check business hours (weekday 8:00-18:00)
- **WHEN** BusinessRulesValidator checks a reservation on Saturday
- **THEN** It returns an error "Reservations only allowed between 8:00 and 18:00 on weekdays"

#### Scenario: Validator allows weekday business hours
- **WHEN** BusinessRulesValidator checks a reservation on Monday at 10:00
- **THEN** It returns no error for this rule

#### Scenario: Validator rejects time before business hours
- **WHEN** BusinessRulesValidator checks a reservation at 7:00 on a weekday
- **THEN** It returns an error "Reservations only allowed between 8:00 and 18:00 on weekdays"

#### Scenario: Validator rejects time after business hours
- **WHEN** BusinessRulesValidator checks a reservation at 19:00 on a weekday
- **THEN** It returns an error "Reservations only allowed between 8:00 and 18:00 on weekdays"

#### Scenario: Validator returns multiple errors
- **WHEN** BusinessRulesValidator checks an invalid reservation with multiple violations
- **THEN** It returns all errors in a list

### Requirement: Validator Configuration
BusinessRulesValidator SHALL accept configurable rule parameters.

#### Scenario: Validator accepts custom advance_days_limit
- **WHEN** BusinessRulesValidator is initialized with advance_days_limit=30
- **THEN** It enforces the custom limit instead of default 90

#### Scenario: Validator accepts custom min_notice_hours
- **WHEN** BusinessRulesValidator is initialized with min_notice_hours=2
- **THEN** It enforces the custom notice period instead of default 1

#### Scenario: Validator accepts custom max_duration_hours
- **WHEN** BusinessRulesValidator is initialized with max_duration_hours=4
- **THEN** It enforces the custom duration instead of default 8

## MODIFIED Requirements

None - This is a new feature implementation.

## REMOVED Requirements

None - This is a new feature implementation.
