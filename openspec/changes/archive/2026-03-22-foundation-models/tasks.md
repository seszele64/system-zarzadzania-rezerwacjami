## 1. Audit Trail Fields

- [ ] 1.1 Create `models/audit.py` with `AuditFields` mixin class
  - Add `created_by: str | None = Field(default=None, max_length=100)`
  - Add `updated_by: str | None = Field(default=None, max_length=100)`
  - Add validation: reject empty strings and whitespace-only values
  - Add `set_created_by(user_id: str)` convenience method
  - Add `set_updated_by(user_id: str)` convenience method
- [ ] 1.2 Update `models/room.py` to inherit from `AuditFields`
  - Add `from models.audit import AuditFields` import
  - Change class definition to `class Room(SQLModel, AuditFields, table=True)`
- [ ] 1.3 Update `models/reservation.py` to inherit from `AuditFields`
  - Add `from models.audit import AuditFields` import
  - Change class definition to `class Reservation(SQLModel, AuditFields, table=True)`
- [ ] 1.4 Add tests for `AuditFields` mixin
  - Test field defaults to None
  - Test field validation (empty string rejection)
  - Test Room inherits audit fields
  - Test Reservation inherits audit fields

## 2. User Model and Role Enum

- [ ] 2.1 Create `models/role.py` with Role enum (Admin, User)
- [ ] 2.2 Create `models/user.py` with User model (id, name, email, role, is_active)
- [ ] 2.3 Add Pydantic validation for User model (name required, email format)

## 3. Pagination Infrastructure

- [ ] 3.1 Create `infrastructure/pagination.py` with PaginatedResult generic class
- [ ] 3.2 Add total, page, page_size, total_pages properties to PaginatedResult
- [ ] 3.3 Add new paginated methods to repository interfaces (backward compatible)
  - RoomRepository: add `get_all_paginated(page: int, page_size: int) -> PaginatedResult[Room]`
  - ReservationRepository: add `find_by_room_id_paginated(room_id: str, page: int, page_size: int) -> PaginatedResult[Reservation]`
  - Keep existing `get_all()` method unchanged (returns `list[Room]`)

## 4. Business Rules Validator

- [ ] 4.1 Create `validation/business_rules_validator.py` with BusinessRulesValidator class
- [ ] 4.2 Implement 90-day advance booking rule
- [ ] 4.3 Implement 1-hour minimum notice rule
- [ ] 4.4 Implement 8-hour maximum duration rule
- [ ] 4.5 Implement 15-minute minimum duration rule
- [ ] 4.6 Implement weekday business hours rule (8:00-18:00)
- [ ] 4.7 Make validator configurable with custom rule parameters
- [ ] 4.8 Return list of all validation errors (not fail-fast)

## 5. Authorization Exceptions

- [ ] 5.1 Create `AuthenticationError` base class in `models/exceptions.py`
- [ ] 5.2 Create `UnauthorizedError` class (401 Unauthorized)
- [ ] 5.3 Create `ForbiddenError` class (403 Forbidden)
