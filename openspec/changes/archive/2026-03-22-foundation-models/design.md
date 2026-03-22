## Context

This design addresses foundational infrastructure needs for the Room Reservation Management System. The system currently has basic Room and Reservation models with timestamps but lacks:

1. **Audit trail fields** (`created_by`, `updated_by`) for tracking entity ownership
2. **User model and Role enum** for authorization foundation
3. **Pagination infrastructure** for handling large datasets
4. **Business rules validator** for reservation constraints

These foundations will support future worktrees implementing authorization, room service enhancements, and reservation management improvements.

## Goals / Non-Goals

**Goals:**
- Add `created_by` and `updated_by` string fields to Room and Reservation models
- Create User model with id, name, email, and Role enum (Admin, User)
- Create PaginatedResult generic class for consistent pagination responses
- Create repository interfaces with pagination support
- Create BusinessRulesValidator with configurable reservation rules
- Add authorization exception classes

**Non-Goals:**
- Implementing actual authentication (tokens, sessions)
- Implementing authorization checks in services
- UI changes or page modifications
- Database migrations (handled in respective worktrees)
- Repository implementations (interfaces only in infrastructure)

## Decisions

### Decision 1: Audit Trail Field Strategy

**Choice**: Add `created_by: str | None` and `updated_by: str | None` nullable fields to both Room and Reservation models.

**Rationale**: 
- Nullable allows existing records to remain valid without migration
- String user_id is flexible - can be replaced with User FK later
- Consistent across both models for uniform audit trail

**Alternatives considered**:
- User foreign key: Too restrictive for initial implementation
- UUID for user IDs: Not needed at foundation stage

### Decision 2: User Model Location

**Choice**: Create `models/user.py` with User model and `models/role.py` with Role enum.

**Rationale**:
- Separates enum from model for cleaner imports
- Role enum can be imported independently when needed
- Follows existing patterns (RoomStatus is in room.py but separate concerns could be split)

**Alternatives considered**:
- Role in same file as User: Mixes concerns
- User in separate module: Over-engineering for single model + enum

### Decision 3: Pagination Approach

**Choice**: Create generic `PaginatedResult[T]` class in `infrastructure/pagination.py`.

**Rationale**:
- Generic type support for any entity type
- Single class handles all pagination needs
- Repository interfaces define paginated methods (not implementations)

**Alternatives considered**:
- Tuple return (items, total): Less explicit, harder to extend
- Dictionary return: No type safety

### Decision 4: Business Rules Validator Design

**Choice**: Create `BusinessRulesValidator` class with configurable rule parameters in `validation/business_rules_validator.py`.

**Rationale**:
- Configurable allows different rule values per context
- Single class with methods for each rule
- Returns list of validation errors (not fail-fast) for complete feedback

**Alternatives considered**:
- Multiple validator classes: Too granular, harder to use
- Decorator-based validation: Overkill for foundation stage

## Risks / Trade-offs

[Risk] Adding fields to existing models → [Mitigation] Fields are nullable, no migration needed for existing records

[Risk] Generic PaginatedResult may not fit all pagination needs → [Mitigation] Can be extended later with additional fields (has_next, has_previous)

[Risk] Business rules validation separate from model validation → [Mitigation] Clear separation - model validates structure, validator validates business constraints

## File Changes

### New Files
- `models/user.py` - User model class
- `models/role.py` - Role enum (Admin, User)
- `infrastructure/pagination.py` - PaginatedResult class
- `validation/business_rules_validator.py` - BusinessRulesValidator class

### Modified Files
- `models/room.py` - Add created_by, updated_by fields
- `models/reservation.py` - Add created_by, updated_by fields

## Open Questions

1. Should created_by be set automatically from a context (e.g., current user)? For now, services will set explicitly.
2. Should pagination default page size be defined here or in configuration? Using sensible defaults (page=1, page_size=50).
