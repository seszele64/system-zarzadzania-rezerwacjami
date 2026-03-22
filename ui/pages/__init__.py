"""Page modules for the Room Reservation Management System UI.

This module contains Streamlit page definitions for:
- Room management (rooms.py)
- Reservation management (reservations.py)
- Availability checking (availability.py)

Example:
    >>> from ui.pages import rooms, reservations, availability
    >>> rooms.render()  # Display room management page
"""

from ui.pages import availability, reservations, rooms

__all__ = [
    "availability",
    "reservations",
    "rooms",
]
