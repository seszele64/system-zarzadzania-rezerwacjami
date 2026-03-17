"""Availability checking page for the Room Reservation Management System.

This module provides the Streamlit page for checking room availability including:
- Availability check form with date/time range selection
- Room list with availability status indicators
- Capacity and amenity filters

Example:
    >>> from ui.pages import availability
    >>> availability.render()  # Display availability checking page
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING

import streamlit as st

from database import get_session
from models import RoomStatus
from repositories import SQLiteReservationRepository, SQLiteRoomRepository
from services import ReservationService

if TYPE_CHECKING:
    from models import Room


def _get_services() -> ReservationService:
    """Create and return a ReservationService instance with database session.

    Returns:
        ReservationService: Configured reservation service.
    """
    with get_session() as session:
        room_repo = SQLiteRoomRepository(session)
        reservation_repo = SQLiteReservationRepository(session)
        return ReservationService(reservation_repo, room_repo)


def _check_room_availability(
    room: Room,
    start_time: datetime,
    end_time: datetime,
) -> bool:
    """Check if a specific room is available for the given time range.

    Args:
        room: The room to check.
        start_time: Start of the time range.
        end_time: End of the time range.

    Returns:
        True if the room is available, False otherwise.
    """
    # First check if room is active
    if room.status != RoomStatus.ACTIVE:
        return False

    # Check for overlapping reservations
    with get_session() as session:
        reservation_repo = SQLiteReservationRepository(session)
        overlapping = reservation_repo.find_by_room_and_timerange(
            room_id=room.id,
            start_time=start_time,
            end_time=end_time,
            active_only=True,
        )
        return len(overlapping) == 0


def _get_all_amenities() -> list[str]:
    """Get a list of all unique amenities across all rooms.

    Returns:
        Sorted list of unique amenity names.
    """
    with get_session() as session:
        room_repo = SQLiteRoomRepository(session)
        rooms = room_repo.get_all(include_inactive=False)

    amenities = set()
    for room in rooms:
        amenities.update(room.amenities)

    return sorted(list(amenities))


def _render_check_form() -> tuple[datetime, datetime, int | None, list[str]] | None:
    """Render the availability check form.

    Returns:
        Tuple of (start_time, end_time, min_capacity, required_amenities) if form
        is submitted, None otherwise.
    """
    with st.container(border=True):
        st.subheader("🔍 Check Availability")

        col1, col2 = st.columns(2)

        with col1:
            # Start time
            default_start = datetime.now() + timedelta(hours=1)
            default_start = default_start.replace(minute=0, second=0, microsecond=0)

            start_date = st.date_input(
                "Start Date",
                value=default_start.date(),
                min_value=datetime.now().date(),
            )
            start_time = st.time_input(
                "Start Time",
                value=default_start.time(),
            )

        with col2:
            # End time
            default_end = default_start + timedelta(hours=1)

            end_date = st.date_input(
                "End Date",
                value=default_end.date(),
                min_value=start_date,
            )
            end_time = st.time_input(
                "End Time",
                value=default_end.time(),
            )

        # Combine date and time
        start_datetime = datetime.combine(start_date, start_time)
        end_datetime = datetime.combine(end_date, end_time)

        # Filters
        st.markdown("---")
        st.write("**Filters**")

        col1, col2 = st.columns(2)

        with col1:
            # Minimum capacity
            min_capacity = st.number_input(
                "Minimum Capacity",
                min_value=1,
                value=1,
                help="Only show rooms with capacity >= this value",
            )

        with col2:
            # Amenities filter
            all_amenities = _get_all_amenities()
            selected_amenities = st.multiselect(
                "Required Amenities",
                options=all_amenities,
                help="Only show rooms with all selected amenities",
            )

        # Check button
        check_submitted = st.button(
            "🔍 Check Availability",
            use_container_width=True,
            type="primary",
        )

        if check_submitted:
            # Validation
            if end_datetime <= start_datetime:
                st.error("❌ End time must be after start time!")
                return None

            return (
                start_datetime,
                end_datetime,
                int(min_capacity) if min_capacity >= 1 else None,
                selected_amenities,
            )

        return None


def _display_room_availability_card(
    room: Room,
    is_available: bool,
    start_time: datetime,
    end_time: datetime,
) -> None:
    """Display a room card with availability status.

    Args:
        room: The room to display.
        is_available: Whether the room is available.
        start_time: Start of checked time range.
        end_time: End of checked time range.
    """
    status_color = "green" if is_available else "red"
    status_text = "✅ Available" if is_available else "❌ Not Available"
    status_bg = "#e6ffe6" if is_available else "#ffe6e6"

    with st.container(border=True):
        # Status header
        st.markdown(
            f"""
            <div style="
                background-color: {status_bg};
                padding: 8px;
                border-radius: 4px;
                text-align: center;
                margin-bottom: 10px;
            ">
                <strong style="color: {status_color};">{status_text}</strong>
            </div>
            """,
            unsafe_allow_html=True,
        )

        col1, col2 = st.columns([3, 2])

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
            st.write("**Room Details**")
            st.write(f"🆔 ID: {room.id}")
            st.write(f"Status: {room.status.value.upper()}")

            # Show current reservations if not available
            if not is_available:
                with get_session() as session:
                    reservation_repo = SQLiteReservationRepository(session)
                    conflicts = reservation_repo.find_by_room_and_timerange(
                        room_id=room.id,
                        start_time=start_time,
                        end_time=end_time,
                        active_only=True,
                    )

                    if conflicts:
                        st.write("**Conflicting Reservations:**")
                        for conflict in conflicts[:3]:  # Show max 3
                            st.caption(
                                f"• {conflict.title}: "
                                f"{conflict.start_time.strftime('%H:%M')} - "
                                f"{conflict.end_time.strftime('%H:%M')}"
                            )


def _render_results(
    start_time: datetime,
    end_time: datetime,
    min_capacity: int | None,
    required_amenities: list[str],
) -> None:
    """Render the availability check results.

    Args:
        start_time: Start of the time range.
        end_time: End of the time range.
        min_capacity: Minimum capacity filter.
        required_amenities: List of required amenities.
    """
    st.markdown("---")
    st.subheader("📊 Results")

    # Display check summary
    st.info(
        f"Checking availability for **{start_time.strftime('%Y-%m-%d %H:%M')}** "
        f"to **{end_time.strftime('%Y-%m-%d %H:%M')}**"
    )

    # Get all active rooms
    with get_session() as session:
        room_repo = SQLiteRoomRepository(session)
        all_rooms = room_repo.get_all(include_inactive=False)

    # Filter by capacity
    if min_capacity:
        all_rooms = [r for r in all_rooms if r.capacity >= min_capacity]

    # Filter by amenities
    if required_amenities:
        all_rooms = [
            r
            for r in all_rooms
            if all(amenity in r.amenities for amenity in required_amenities)
        ]

    if not all_rooms:
        st.warning("No rooms match the selected filters.")
        return

    # Check availability for each room
    available_count = 0
    unavailable_count = 0

    # Sort rooms: available first, then by capacity
    room_statuses = []
    for room in all_rooms:
        is_available = _check_room_availability(room, start_time, end_time)
        room_statuses.append((room, is_available))
        if is_available:
            available_count += 1
        else:
            unavailable_count += 1

    # Sort: available first, then by capacity
    room_statuses.sort(key=lambda x: (not x[1], -x[0].capacity))

    # Summary
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Rooms", len(all_rooms))
    with col2:
        st.metric("Available", available_count, delta=None)
    with col3:
        st.metric("Unavailable", unavailable_count, delta=None)

    # Display rooms
    st.markdown("### Room Details")

    for room, is_available in room_statuses:
        _display_room_availability_card(room, is_available, start_time, end_time)


def _render_quick_check() -> None:
    """Render quick check section with preset time ranges."""
    st.markdown("---")
    st.subheader("⚡ Quick Checks")

    col1, col2, col3, col4 = st.columns(4)

    now = datetime.now()

    quick_checks = [
        ("Next Hour", now + timedelta(hours=1), now + timedelta(hours=2)),
        ("This Afternoon", now.replace(hour=14), now.replace(hour=18)),
        (
            "Tomorrow",
            now + timedelta(days=1, hours=9),
            now + timedelta(days=1, hours=17),
        ),
        ("Next Week", now + timedelta(weeks=1), now + timedelta(weeks=1, hours=8)),
    ]

    for idx, (label, start, end) in enumerate(quick_checks):
        with [col1, col2, col3, col4][idx]:
            if st.button(label, use_container_width=True):
                st.session_state["quick_check_start"] = start
                st.session_state["quick_check_end"] = end
                st.rerun()


def render() -> None:
    """Render the availability checking page.

    This is the main entry point for the availability page.
    It provides a form to check room availability for specific time ranges
    and displays results with filtering options.
    """
    st.header("🔍 Check Availability")

    # Initialize session state for quick checks
    if "quick_check_start" not in st.session_state:
        st.session_state["quick_check_start"] = None
    if "quick_check_end" not in st.session_state:
        st.session_state["quick_check_end"] = None

    # Render check form
    result = _render_check_form()

    # Handle quick check data
    if st.session_state["quick_check_start"] and st.session_state["quick_check_end"]:
        start = st.session_state["quick_check_start"]
        end = st.session_state["quick_check_end"]

        # Clear quick check data
        st.session_state["quick_check_start"] = None
        st.session_state["quick_check_end"] = None

        # Render results with quick check times
        _render_results(start, end, 1, [])
    elif result:
        start_time, end_time, min_capacity, required_amenities = result
        _render_results(start_time, end_time, min_capacity, required_amenities)
    else:
        # Show quick check options
        _render_quick_check()

        # Show all rooms without availability check
        st.markdown("---")
        st.subheader("📋 All Active Rooms")

        with get_session() as session:
            room_repo = SQLiteRoomRepository(session)
            all_rooms = room_repo.get_all(include_inactive=False)

        if all_rooms:
            st.caption(f"Showing {len(all_rooms)} active rooms")
            for room in all_rooms:
                with st.container(border=True):
                    col1, col2 = st.columns([3, 2])

                    with col1:
                        st.subheader(room.name)
                        st.caption(f"📍 {room.location}")
                        st.write(f"👥 Capacity: {room.capacity} people")

                        if room.amenities:
                            amenities_str = ", ".join(room.amenities)
                            st.write(f"🛠️ Amenities: {amenities_str}")

                    with col2:
                        st.write(f"**Status:** {room.status.value.upper()}")
                        st.write(f"🆔 ID: {room.id}")
        else:
            st.info("No active rooms available.")
