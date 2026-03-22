# OpenSpec Change Proposal: Foundation Models

## Why

Establishing foundational infrastructure is critical to support future worktrees implementing audit trail, pagination, user management, and business rules validation. This change provides the base models and abstractions that other features will depend upon, avoiding duplication and ensuring consistency across the system.

## What Changes

- Add `created_by` and `updated_by` audit fields to Room and Reservation models
- Create User model with Role enum (Admin, User) for authorization foundation
- Create PaginatedResult class and pagination repository interfaces
- Create reservation business rules validator module with configurable rules
- Add authorization exception classes

## Capabilities

### New Capabilities

- `models/audit-trail`: Add `created_by` and `updated_by` fields to track who creates/updates entities
- `models/user`: User model with Role enum for role-based access control foundation
- `infrastructure/pagination`: PaginatedResult type and repository pagination interfaces
- `validation/business-rules`: Reservation business rules validator (90-day advance, 1-hour notice, 8-hour max, 15-min min, business hours 8:00-18:00 weekdays)

### Modified Capabilities

- `room`: Add audit trail fields (created_by, updated_by) to existing Room model
- `reservation`: Add audit trail fields (created_by, updated_by) to existing Reservation model

## Impact

- **New Files**: `models/user.py`, `models/role.py`, `infrastructure/pagination.py`, `validation/business_rules_validator.py`
- **Modified Files**: `models/room.py`, `models/reservation.py`
- **Dependencies**: Issues #3 (Pagination), #6 (Audit Trail - models), #2 (Business Rules validator foundation)
