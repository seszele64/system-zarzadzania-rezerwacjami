# Design: Room Service Repository Improvements

## Architecture Overview

This change implements three critical enhancements to the room management system while maintaining the existing repository pattern architecture.

## Technical Approach

### Issue #4: Prevent Room Deletion with Active Reservations

#### Design Decision
- Add `has_active_reservations` method to `ReservationRepository` to check for confirmed reservations with future end times
- Modify `RoomService.delete_room` to perform the check and raise `RoomHasActiveReservationsError`
- The check is performed at the service layer to allow for future extension (e.g., considering pending reservations)

#### File Changes

**`repositories/base.py`** - Add abstract method:
```python
@abstractmethod
def has_active_reservations(self, room_id: str) -> bool:
    """Check if a room has any active (confirmed, future-ending) reservations.
    
    Args:
        room_id: The room identifier to check.
    
    Returns:
        True if active reservations exist, False otherwise.
    """
    pass
```

**`repositories/reservation_repository.py`** - Implement:
```python
def has_active_reservations(self, room_id: str) -> bool:
    from datetime import datetime
    statement = select(Reservation).where(
        Reservation.room_id == room_id,
        Reservation.status == "confirmed",
        Reservation.end_time > datetime.now(),
    )
    result = self._session.exec(statement).first()
    return result is not None
```

**`services/room_service.py`** - Modify delete_room:
```python
def delete_room(self, room_id: str) -> bool:
    """Soft delete a room (sets status to INACTIVE).
    
    Raises:
        RoomHasActiveReservationsError: If the room has active reservations.
    """
    if self._room_repo.has_active_reservations(room_id):
        raise RoomHasActiveReservationsError(
            f"Room '{room_id}' cannot be deleted because it has active reservations"
        )
    return self._room_repo.delete(room_id)
```

### Issue #5: Duplicate Room Name Validation

#### Design Decision
- Add `exists_by_name` method with case-insensitive comparison
- Use `LOWER()` SQL function for case-insensitive matching
- The `exclude_id` parameter allows checking for duplicates while updating

#### File Changes

**`repositories/base.py`** - Add abstract method:
```python
@abstractmethod
def exists_by_name(self, name: str, exclude_id: str | None = None) -> bool:
    """Check if a room with the given name exists (case-insensitive).
    
    Args:
        name: The room name to check.
        exclude_id: Optional room ID to exclude from the check (for updates).
    
    Returns:
        True if a room with the name exists, False otherwise.
    """
    pass
```

**`repositories/room_repository.py`** - Implement:
```python
def exists_by_name(self, name: str, exclude_id: str | None = None) -> bool:
    statement = select(Room).where(func.lower(Room.name) == func.lower(name))
    if exclude_id:
        statement = statement.where(Room.id != exclude_id)
    result = self._session.exec(statement).first()
    return result is not None
```

**`services/room_service.py`** - Modify create_room and update_room:
```python
def create_room(
    self,
    name: str,
    capacity: int,
    location: str,
    amenities: list[str] | None = None,
    created_by: str | None = None,
) -> Room:
    # Validate unique name
    if self._room_repo.exists_by_name(name):
        raise DuplicateRoomNameError(f"Room with name '{name}' already exists")
    # ... rest of creation

def update_room(
    self,
    room_id: str,
    updated_by: str | None = None,
    **kwargs,
) -> Room:
    # If name is being updated, validate uniqueness
    if "name" in kwargs:
        if self._room_repo.exists_by_name(kwargs["name"], exclude_id=room_id):
            raise DuplicateRoomNameError(
                f"Room with name '{kwargs['name']}' already exists"
            )
    # ... rest of update
```

### Issue #6: Audit Trail in RoomService

#### Design Decision
- Add `created_by` and `updated_by` parameters to respective service methods
- These are stored as optional fields on the Room model (already exists from foundation-models)
- The service accepts `None` for backwards compatibility

#### File Changes

**`services/room_service.py`** - Modify signatures:
```python
def create_room(
    self,
    name: str,
    capacity: int,
    location: str,
    amenities: list[str] | None = None,
    created_by: str | None = None,  # NEW
) -> Room:
    room = Room(
        # ... existing fields
        created_by=created_by,
    )
    return self._room_repo.save(room)

def update_room(
    self,
    room_id: str,
    updated_by: str | None = None,  # NEW
    **kwargs,
) -> Room:
    room = self._room_repo.get(room_id)
    if room is None:
        raise RoomNotFoundError(f"Room '{room_id}' not found")
    
    room.updated_by = updated_by  # NEW
    # ... rest of update
```

### New Exception Classes

**`models/exceptions.py`** - Add:
```python
class RoomHasActiveReservationsError(ReservationError):
    """Raised when attempting to delete a room with active reservations."""
    pass


class DuplicateRoomNameError(ReservationError):
    """Raised when attempting to create/update a room with a duplicate name."""
    pass
```

## Dependencies

### Dependencies Added
- None (using existing SQLModel and SQLAlchemy functions)

### Dependencies Modified
- `repositories/base.py` - Add abstract methods
- `repositories/room_repository.py` - Implement new methods
- `repositories/reservation_repository.py` - Implement new method
- `services/room_service.py` - Add validation and audit parameters
- `models/exceptions.py` - Add new exception classes

## Testing Strategy

### Unit Tests
- `test_room_service.py` - Test deletion prevention, duplicate name validation, audit fields
- `test_room_repository.py` - Test case-insensitive name lookup
- `test_reservation_repository.py` - Test has_active_reservations method

### Integration Tests
- Test full flow of deleting room with/without reservations
- Test concurrent name validation scenarios

## Error Handling

| Error Condition | Exception | HTTP Code (if API) |
|----------------|----------|-------------------|
| Room has active reservations | `RoomHasActiveReservationsError` | 409 Conflict |
| Duplicate room name | `DuplicateRoomNameError` | 409 Conflict |
| Room not found | `RoomNotFoundError` | 404 Not Found |
