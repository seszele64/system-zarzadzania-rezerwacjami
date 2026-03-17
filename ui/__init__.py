"""UI package for the Room Reservation Management System.

This module provides the Streamlit-based user interface components
and page layouts for the reservation system.

Modules:
    pages: Streamlit page definitions for room, reservation, and availability views.
    components: Reusable UI components and widgets.

Example:
    >>> from ui.pages import rooms, reservations, availability
    >>> rooms.render()  # Display room management page
"""

from ui import components, pages

__all__ = [
    "components",
    "pages",
]
