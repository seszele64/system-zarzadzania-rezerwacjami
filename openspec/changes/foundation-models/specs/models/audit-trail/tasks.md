# Tasks for Audit Trail Implementation

## Implementation Tasks

### 1. Audit Fields Infrastructure

- [ ] **1.1**: Add AuditFields mixin to models/audit.py
  - Create `AuditFields` class with `created_by` and `updated_by` fields
  - Both fields are `str | None` with default value `None`
  - Add validation to reject empty strings and whitespace-only strings

- [ ] **1.2**: Update Room model to inherit from AuditFields
  - Modify Room class to include `AuditFields` as base class
  - Remove `created_by` and `updated_by` field definitions from Room
  - Verify fields are inherited from mixin

- [ ] **1.3**: Update Reservation model to inherit from AuditFields
  - Modify Reservation class to include `AuditFields` as base class
  - Remove `created_by` and `updated_by` field definitions from Reservation
  - Verify fields are inherited from mixin

- [ ] **1.4**: Add field validation tests for AuditFields mixin
  - Test empty string rejection
  - Test whitespace-only string rejection
  - Test None values are accepted

- [ ] **1.5**: Create models/audit.py with AuditFields mixin
  - File location: `models/audit.py`
  - Export `AuditFields` class
  - Include proper docstrings

### 2. Repository Layer Updates

- [ ] **2.1**: Update in-memory repositories to handle audit fields
  - Ensure repositories pass through audit field values

- [ ] **2.2**: Add database schema migration for audit fields (future)

### 3. Service Layer Updates

- [ ] **3.1**: Update room service to set audit fields
  - Set `created_by` on new room creation
  - Set `updated_by` on room updates

- [ ] **3.2**: Update reservation service to set audit fields
  - Set `created_by` on new reservation creation
  - Set `updated_by` on reservation updates

### 4. UI Layer Updates

- [ ] **4.1**: Update room forms to capture user ID
  - Add hidden field or auto-capture current user

- [ ] **4.2**: Update reservation forms to capture user ID
  - Add hidden field or auto-capture current user

### 5. Testing

- [ ] **5.1**: Add unit tests for AuditFields mixin
- [ ] **5.2**: Update existing Room model tests
- [ ] **5.3**: Update existing Reservation model tests
- [ ] **5.4**: Run full test suite and verify all tests pass