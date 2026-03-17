# User Guide - Room Reservation Management System

This guide provides step-by-step instructions for using the Room Reservation Management System web interface.

## Getting Started

1. Start the application:
   ```bash
   streamlit run main.py
   ```

2. Open your browser to `http://localhost:8501`

3. Use the sidebar navigation to switch between pages:
   - **Rooms** - Manage meeting rooms
   - **Reservations** - Create and view reservations
   - **Check Availability** - Find available rooms for specific times

---

## Rooms Page

The Rooms page allows you to manage meeting rooms in the system.

### Viewing Rooms

When you navigate to the Rooms page, you'll see a table displaying all active rooms with:
- **Name** - Room identifier
- **Capacity** - Maximum number of people
- **Location** - Physical location (floor, building)
- **Amenities** - Available features (projector, whiteboard, etc.)
- **Status** - Current availability

### Adding a New Room

To create a new meeting room:

1. Click the **"Add New Room"** expander
2. Fill in the required fields:
   - **Room Name** - Enter a descriptive name (e.g., "Conference Room A")
   - **Capacity** - Enter the maximum number of people (must be > 0)
   - **Location** - Enter the physical location (e.g., "Floor 2, Building B")
3. Optionally add amenities by selecting from the dropdown:
   - Projector
   - Whiteboard
   - Video Conferencing
   - Phone
   - TV Screen
4. Click **"Create Room"**

### Editing a Room

To modify an existing room:

1. Find the room in the list
2. Click the **"Edit"** button next to the room
3. Modify the desired fields (name, capacity, location, amenities)
4. Click **"Update Room"**

> **Note**: The system uses optimistic locking to prevent conflicts. If another user modifies the room simultaneously, you'll receive an error and should refresh the page.

### Deleting a Room

To remove a room from active use:

1. Find the room in the list
2. Click the **"Delete"** button
3. Confirm the deletion

> **Note**: This is a soft delete. The room is marked as inactive but preserved in the database to maintain reservation history.

---

## Reservations Page

The Reservations page allows you to create and manage room bookings.

### Viewing Reservations

The page displays all confirmed reservations in a table with:
- **Title** - Purpose of the reservation
- **Room** - The reserved room name
- **User** - Who made the reservation
- **Start Time** - When the reservation begins
- **End Time** - When the reservation ends
- **Status** - Current state (confirmed/cancelled)

You can filter to show only active reservations or all reservations (including cancelled).

### Creating a Reservation

To book a room:

1. Navigate to the Reservations page
2. Click the **"Create New Reservation"** expander
3. Fill in the reservation details:
   - **Select Room** - Choose from available rooms (dropdown)
   - **Your Name/User ID** - Enter an identifier for the person booking
   - **Title** - Enter a title or purpose for the meeting
   - **Date** - Select the reservation date
   - **Start Time** - Select when the reservation begins
   - **End Time** - Select when the reservation ends
4. Click **"Create Reservation"**

#### Important Validation Rules

- **End time must be after start time** - The reservation must have a valid duration
- **No overlapping reservations** - The system prevents double-booking. If someone else books the same time slot, you'll receive an error
- **Room must exist** - The selected room must be active in the system

### Canceling a Reservation

To cancel an existing reservation:

1. Find the reservation in the list
2. Click the **"Cancel"** button
3. The reservation status changes to "cancelled"

> **Note**: Cancelled reservations remain visible in the system for historical purposes but are marked as cancelled.

---

## Check Availability Page

The Check Availability page helps you find rooms that are free for a specific time slot.

### Finding Available Rooms

1. Navigate to the Check Availability page
2. Select the **date** you want to book
3. Select the **start time** and **end time**
4. Optionally apply filters:
   - **Minimum Capacity** - Filter by number of attendees
   - **Amenities** - Filter by required features (projector, whiteboard, etc.)
5. Click **"Check Availability"**

### Understanding the Results

The results display:
- All rooms that are available for the selected time
- Each room shows its name, capacity, location, and amenities
- Rooms that don't meet your filter criteria are excluded

### Common Workflow: Book a Room After Checking Availability

1. Use **Check Availability** to find free rooms
2. Note the room name that works for you
3. Go to **Reservations** page
4. Create a new reservation using that room

---

## Concurrency and Locking

The system is designed to handle multiple users making reservations simultaneously.

### How It Works

1. **When you create a reservation**, the system:
   - Acquires an exclusive database lock
   - Checks for conflicts within the lock
   - Creates the reservation if no conflicts
   - Releases the lock

2. **If two people try to book the same room**:
   - The first user completes their booking
   - The second user receives a "room unavailable" error
   - They must choose a different time slot

3. **Retry logic**:
   - If the database is busy, the system automatically retries up to 3 times
   - Each retry uses exponential backoff to reduce contention

### What to Do If You Get an Error

- **"Room is not available"** - Choose a different time slot
- **"Database is locked"** - Wait a moment and try again
- **"Room was modified"** - Refresh the page and retry

---

## Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| Room not appearing in dropdown | Ensure the room status is "active" |
| Can't create reservation | Check that start time is before end time |
| Error about database locked | Wait a few seconds and retry |
| Room already booked | Select a different time slot |

### Getting Help

If you encounter persistent issues:
1. Refresh the page
2. Check that no other users have active reservations for that time
3. Verify the room is active (not deleted or in maintenance)

---

## Keyboard Shortcuts

Streamlit supports several keyboard shortcuts:

- **Ctrl/Cmd + Enter** - Submit forms
- **Ctrl/Cmd + C/V** - Copy/paste in text fields
- **Tab** - Navigate between form fields

---

## Best Practices

1. **Plan ahead** - Check availability before attempting to reserve
2. **Book appropriate duration** - Only reserve the time you need
3. **Cancel when needed** - Cancel reservations you won't use so others can book
4. **Use descriptive titles** - Help others understand room usage
5. **Consider capacity** - Choose rooms sized appropriately for your group
