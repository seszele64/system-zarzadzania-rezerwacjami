# Proposal: Room Service Repository Improvements

## Why

This change addresses three critical issues in the room management system: preventing room deletion when active reservations exist, enforcing case-insensitive unique room names, and adding user audit tracking to the RoomService layer. These improvements enhance data integrity and provide better accountability for room management operations.

## Scope

### In scope:
- Adding `has_active_reservations` method to `ReservationRepository` for checking future active reservations
- Modifying `RoomService.delete_room` to prevent deletion when active reservations exist
- Adding case-insensitive room name existence check to `RoomRepository`
- Updating `RoomService.create_room` and `update_room` to validate unique room names
- Adding `created_by` and `updated_by` user ID parameters to RoomService methods for audit trail
- Creating `RoomHasActiveReservationsError` exception for deletion conflicts
- Creating `DuplicateRoomNameError` exception for name validation failures

### Out of scope:
- UI changes for displaying audit information
- Changes to ReservationService audit fields (handled in separate change)
- Database schema migrations (assumed to be applied)
- In-memory repository implementations

## Approach

### Issue #4: Prevent Room Deletion with Active Reservations
1. Add abstract method `has_active_reservations(room_id: str) -> bool` to `ReservationRepository` base class
2. Implement in `SQLiteReservationRepository` using SQL query to check for confirmed reservations with future end times
3. Add `RoomHasActiveReservationsError` exception
4. Modify `RoomService.delete_room` to call repository check and raise exception if reservations exist

### Issue #5: Duplicate Room Name Validation
1. Add abstract method `exists_by_name(name: str, exclude_id: str | None = None) -> bool` to `RoomRepository` base class
2. Implement case-insensitive lookup using SQL `LOWER()` function
3. Add `DuplicateRoomNameError` exception
4. Modify `RoomService.create_room` to validate name uniqueness before creation
5. Modify `RoomService.update_room` to validate name uniqueness (excluding current room) before update

### Issue #6: Audit Trail in RoomService
1. Add `created_by: str | None = None` parameter to `RoomService.create_room`
2. Add `updated_by: str | None = None` parameter to `RoomService.update_room`
3. Store user IDs in `created_by` and `updated_by` fields on the Room model
4. Note: Model already has these fields from foundation-models change

### File Changes
- `repositories/base.py` - Add abstract methods
- `repositories/room_repository.py` - Implement case-insensitive name lookup
- `repositories/reservation_repository.py` - Implement has_active_reservations
- `services/room_service.py` - Add validation and audit parameters
- `models/exceptions.py` - Add new exception classes
