"""Room management page for the Room Reservation Management System.

This module provides the Streamlit page for managing rooms including:
- Room list view with status indicators
- Room creation form
- Room edit functionality
- Room delete (soft delete) functionality

Example:
    >>> from ui.pages import rooms
    >>> rooms.render()  # Display room management page
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import streamlit as st

from database import get_session
from models import RoomStatus
from models.schemas import RoomDTO
from repositories import SQLiteReservationRepository, SQLiteRoomRepository
from services import RoomService

if TYPE_CHECKING:
    pass


def _get_room_service() -> RoomService:
    """Create and return a RoomService instance with database session.

    Returns:
        RoomService: Configured room service with SQLite repository.
    """
    with get_session() as session:
        room_repo = SQLiteRoomRepository(session)
        reservation_repo = SQLiteReservationRepository(session)
        return RoomService(room_repo, reservation_repo)


def _get_status_color(status: str) -> str:
    """Get the display color for a room status.

    Args:
        status: The room status string to get color for.

    Returns:
        str: Color code for the status (CSS color name).
    """
    colors = {
        "active": "green",
        "inactive": "gray",
        "maintenance": "orange",
    }
    return colors.get(status, "black")


def _get_status_emoji(status: str) -> str:
    """Get emoji icon for a room status.

    Args:
        status: The room status string to get emoji for.

    Returns:
        str: Emoji representing the status.
    """
    emojis = {
        "active": "✅",
        "inactive": "⚫",
        "maintenance": "🔧",
    }
    return emojis.get(status, "❓")


def _display_room_card(room: RoomDTO) -> None:
    """Display a room card with all its details.

    Args:
        room: The room DTO to display.
    """
    status_color = _get_status_color(room.status)
    status_emoji = _get_status_emoji(room.status)

    with st.container(border=True):
        col1, col2, col3 = st.columns([3, 2, 1])

        with col1:
            st.subheader(room.name)
            st.caption(f"📍 {room.location}")
            st.write(f"👥 Capacity: {room.capacity} people")

            if room.amenities:
                amenities_str = ", ".join(room.amenities)
                st.write(f"🛠️ Amenities: {amenities_str}")
            else:
                st.write("🛠️ Amenities: None")

        with col2:
            st.markdown(
                f"""
                <div style="text-align: center;">
                    <p><strong>Status</strong></p>
                    <p style="color: {status_color}; font-size: 1.2em;">
                        {status_emoji} {room.status.upper()}
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col3:
            # Edit button
            if st.button("✏️ Edit", key=f"edit_{room.id}", use_container_width=True):
                st.session_state[f"editing_room_{room.id}"] = True
                st.rerun()

            # Delete button (only for active rooms)
            if room.status == "active" and st.button(
                "🗑️ Delete",
                key=f"delete_{room.id}",
                use_container_width=True,
            ):
                _handle_delete_room(room.id)


def _handle_delete_room(room_id: str) -> None:
    """Handle room deletion (soft delete).

    Args:
        room_id: ID of the room to delete.
    """
    with get_session() as session:
        room_repo = SQLiteRoomRepository(session)
        reservation_repo = SQLiteReservationRepository(session)
        room_service = RoomService(room_repo, reservation_repo)

        try:
            room_service.delete_room(room_id)
            st.success("✅ Room deleted successfully!")
            st.rerun()
        except Exception as e:
            st.error(f"❌ Error deleting room: {e}")


def _render_room_form(
    room_id: str | None = None,
    is_edit: bool = False,
) -> None:
    """Render a form for creating or editing a room.

    Args:
        room_id: The room ID to edit, or None for new room.
        is_edit: Whether this is an edit form.
    """
    form_title = "✏️ Edit Room" if is_edit else "➕ Create New Room"

    # Fetch room data if editing
    room = None
    if is_edit and room_id:
        with get_session() as session:
            room_repo = SQLiteRoomRepository(session)
            reservation_repo = SQLiteReservationRepository(session)
            room_service = RoomService(room_repo, reservation_repo)
            room = room_service.get_room(room_id)

    with st.form(form_title, clear_on_submit=True):
        st.subheader(form_title)

        # Room name
        name = st.text_input(
            "Room Name*",
            value=room.name if room else "",
            max_chars=100,
            help="Enter a unique name for the room (1-100 characters)",
        )

        col1, col2 = st.columns(2)

        with col1:
            # Capacity
            capacity = st.number_input(
                "Capacity*",
                min_value=1,
                value=room.capacity if room else 1,
                help="Maximum number of people the room can accommodate",
            )

        with col2:
            # Location
            location = st.text_input(
                "Location*",
                value=room.location if room else "",
                help="Physical location (e.g., Floor 1, Building A)",
            )

        # Amenities (comma-separated)
        help_text = (
            "List amenities separated by commas (e.g., projector, whiteboard, wifi)"
        )
        amenities_str = st.text_input(
            "Amenities (comma-separated)",
            value=", ".join(room.amenities) if room and room.amenities else "",
            help=help_text,
        )

        # Status (only for edit)
        status = RoomStatus.ACTIVE
        if is_edit and room:
            status_options = [
                RoomStatus.ACTIVE,
                RoomStatus.INACTIVE,
                RoomStatus.MAINTENANCE,
            ]
            # Convert string status to enum for index lookup
            status_idx = status_options.index(RoomStatus(room.status))
            status = st.selectbox(
                "Status",
                status_options,
                index=status_idx,
                format_func=lambda x: x.value.upper(),
            )

        # Submit buttons
        col1, col2 = st.columns(2)

        with col1:
            submitted = st.form_submit_button(
                "💾 Save Room",
                use_container_width=True,
                type="primary",
            )

        with col2:
            cancelled = st.form_submit_button(
                "❌ Cancel",
                use_container_width=True,
            )

        if cancelled:
            # Clear editing state
            if is_edit and room_id:
                st.session_state.pop(f"editing_room_{room_id}", None)
            st.session_state.pop("show_create_form", None)
            st.rerun()

        if submitted:
            # Parse amenities
            amenities = [a.strip() for a in amenities_str.split(",") if a.strip()]

            with get_session() as session:
                room_repo = SQLiteRoomRepository(session)
                reservation_repo = SQLiteReservationRepository(session)
                room_service = RoomService(room_repo, reservation_repo)

                try:
                    if is_edit and room_id:
                        # Update existing room
                        room_service.update_room(
                            room_id=room_id,
                            name=name,
                            capacity=int(capacity),
                            location=location,
                            amenities=amenities,
                            status=status,
                        )
                        st.success(f"✅ Room '{name}' updated successfully!")
                        st.session_state.pop(f"editing_room_{room_id}", None)
                    else:
                        # Create new room
                        room_service.create_room(
                            name=name,
                            capacity=int(capacity),
                            location=location,
                            amenities=amenities,
                        )
                        st.success(f"✅ Room '{name}' created successfully!")
                        st.session_state.pop("show_create_form", None)

                    st.rerun()

                except ValueError as e:
                    st.error(f"❌ Validation error: {e}")
                except Exception as e:
                    st.error(f"❌ Error: {e}")


def _render_room_list() -> None:
    """Render the list of all rooms with filtering options."""
    st.subheader("Room List")

    # Filters
    col1, col2 = st.columns(2)

    with col1:
        include_inactive = st.checkbox(
            "Show inactive rooms",
            value=False,
            help="Include inactive and maintenance rooms in the list",
        )

    with col2:
        search_term = st.text_input(
            "🔍 Search by location",
            placeholder="Enter location to filter...",
            help="Filter rooms by location",
        )

    # Get rooms as DTOs (safe to use outside session context)
    with get_session() as session:
        room_repo = SQLiteRoomRepository(session)
        reservation_repo = SQLiteReservationRepository(session)
        room_service = RoomService(room_repo, reservation_repo)

        if search_term:
            rooms = room_service.get_rooms_by_location_dto(search_term)
            if not include_inactive:
                rooms = [r for r in rooms if r.status == "active"]
        else:
            rooms = room_service.get_all_rooms_dto(include_inactive=include_inactive)

    # Display room count
    st.caption(f"Found {len(rooms)} room(s)")

    if not rooms:
        st.info("No rooms found. Create a new room to get started!")
        return

    # Display rooms
    for room in rooms:
        # Check if this room is being edited
        if st.session_state.get(f"editing_room_{room.id}"):
            _render_room_form(room.id, is_edit=True)
        else:
            _display_room_card(room)


def render() -> None:
    """Render the room management page.

    This is the main entry point for the rooms page.
    It displays the room list and provides options to create new rooms.
    """
    st.header("🚪 Room Management")

    # Create room button
    col1, col2 = st.columns([1, 4])
    with col1:
        if st.button(
            "➕ Create New Room",
            use_container_width=True,
            type="primary",
        ):
            st.session_state["show_create_form"] = True
            st.rerun()

    st.markdown("---")

    # Show create form if requested
    if st.session_state.get("show_create_form"):
        _render_room_form()

    # Always show room list
    _render_room_list()
