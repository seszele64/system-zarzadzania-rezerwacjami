"""Reservation management page for the Room Reservation Management System.

This module provides the Streamlit page for managing reservations including:
- Reservation list view with filters
- Reservation creation form with room selection and time range
- Reservation edit functionality
- Reservation cancellation

Example:
    >>> from ui.pages import reservations
    >>> reservations.render()  # Display reservation management page
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING

import streamlit as st

from database import get_session
from models.exceptions import (
    InvalidReservationError,
    RoomNotFoundError,
    RoomUnavailableError,
)
from models.schemas import ReservationDTO, RoomDTO
from repositories import SQLiteReservationRepository, SQLiteRoomRepository
from services import ReservationService, RoomService

if TYPE_CHECKING:
    pass


def _get_services() -> tuple[ReservationService, RoomService]:
    """Create and return service instances with database session.

    Returns:
        Tuple of (ReservationService, RoomService) configured with SQLite.
    """
    with get_session() as session:
        room_repo = SQLiteRoomRepository(session)
        reservation_repo = SQLiteReservationRepository(session)
        room_service = RoomService(room_repo, reservation_repo)
        reservation_service = ReservationService(reservation_repo, room_repo)
        return reservation_service, room_service


def _format_datetime(dt: datetime) -> str:
    """Format datetime for display.

    Args:
        dt: Datetime to format.

    Returns:
        Formatted datetime string.
    """
    return dt.strftime("%Y-%m-%d %H:%M")


def _get_status_badge(status: str) -> str:
    """Get HTML status badge for reservation.

    Args:
        status: The reservation status.

    Returns:
        HTML string with styled badge.
    """
    colors = {
        "CONFIRMED": ("green", "✅"),
        "CANCELLED": ("red", "❌"),
    }
    color, emoji = colors.get(status, ("gray", "❓"))
    return f"""
    <span style="
        background-color: {color};
        color: white;
        padding: 4px 8px;
        border-radius: 4px;
        font-size: 0.85em;
    ">
        {emoji} {status}
    </span>
    """


def _display_reservation_card(
    reservation: ReservationDTO, room: RoomDTO | None
) -> None:
    """Display a reservation card with all its details.

    Args:
        reservation: The reservation to display (as DTO).
        room: The room for this reservation (as DTO), or None if not found.
    """
    room_name = room.name if room else "Unknown Room"

    with st.container(border=True):
        col1, col2, col3 = st.columns([3, 2, 1])

        with col1:
            st.subheader(reservation.title)
            st.caption(f"🆔 {reservation.id}")
            st.write(f"🏢 Room: {room_name}")
            st.write(f"👤 User: {reservation.user_id}")

        with col2:
            st.write("📅 Schedule")
            st.write(f"🕐 Start: {_format_datetime(reservation.start_time)}")
            st.write(f"🕐 End: {_format_datetime(reservation.end_time)}")
            duration = reservation.end_time - reservation.start_time
            hours = duration.total_seconds() / 3600
            st.caption(f"⏱️ Duration: {hours:.1f} hours")

        with col3:
            st.markdown(_get_status_badge(reservation.status), unsafe_allow_html=True)

            # Edit button (only for confirmed reservations)
            if reservation.status == "CONFIRMED":
                if st.button(
                    "✏️ Edit",
                    key=f"edit_res_{reservation.id}",
                    use_container_width=True,
                ):
                    st.session_state[f"editing_reservation_{reservation.id}"] = True
                    st.rerun()

                # Cancel button
                if st.button(
                    "🚫 Cancel",
                    key=f"cancel_res_{reservation.id}",
                    use_container_width=True,
                ):
                    _handle_cancel_reservation(reservation.id)


def _handle_cancel_reservation(reservation_id: str) -> None:
    """Handle reservation cancellation.

    Args:
        reservation_id: ID of the reservation to cancel.
    """
    with get_session() as session:
        room_repo = SQLiteRoomRepository(session)
        reservation_repo = SQLiteReservationRepository(session)
        reservation_service = ReservationService(reservation_repo, room_repo)

        try:
            reservation_service.cancel_reservation(reservation_id)
            st.success("✅ Reservation cancelled successfully!")
            st.rerun()
        except RoomNotFoundError:
            st.error("❌ Reservation not found!")
        except Exception as e:
            st.error(f"❌ Error cancelling reservation: {e}")


def _render_reservation_form(
    reservation: ReservationDTO | None = None,
    is_edit: bool = False,
) -> None:
    """Render a form for creating or editing a reservation.

    Args:
        reservation: The reservation to edit (as DTO), or None for new reservation.
        is_edit: Whether this is an edit form.
    """
    form_title = "✏️ Edit Reservation" if is_edit else "➕ Create New Reservation"

    with st.form(form_title, clear_on_submit=True):
        st.subheader(form_title)

        # Get active rooms as DTOs
        with get_session() as session:
            room_repo = SQLiteRoomRepository(session)
            reservation_repo = SQLiteReservationRepository(session)
            room_service = RoomService(room_repo, reservation_repo)
            room_dtos = room_service.get_all_rooms_dto(include_inactive=False)

        if not room_dtos:
            st.error("No active rooms available. Please create a room first.")
            return

        # Build room choices for dropdown
        room_ids = [r.id for r in room_dtos]
        room_names = [r.name for r in room_dtos]

        default_room_idx = 0
        if is_edit and reservation:
            try:
                default_room_idx = room_ids.index(reservation.room_id)
            except ValueError:
                default_room_idx = 0

        selected_room_idx = st.selectbox(
            "Select Room*",
            range(len(room_names)),
            index=default_room_idx,
            format_func=lambda i: room_names[i],
            help="Choose the room for this reservation",
        )
        room_id = room_ids[selected_room_idx]

        col1, col2 = st.columns(2)

        with col1:
            # User ID
            user_id = st.text_input(
                "User ID*",
                value=reservation.user_id if reservation else "",
                help="Enter the user ID for this reservation",
            )

        with col2:
            # Title
            title = st.text_input(
                "Reservation Title*",
                value=reservation.title if reservation else "",
                help="Enter a title or purpose for the reservation",
            )

        # Date and time selection
        col1, col2 = st.columns(2)

        with col1:
            # Start time
            default_start = datetime.now() + timedelta(hours=1)
            if is_edit and reservation:
                default_start = reservation.start_time

            start_date = st.date_input(
                "Start Date*",
                value=default_start.date(),
                min_value=datetime.now().date(),
            )
            start_time = st.time_input(
                "Start Time*",
                value=default_start.time(),
            )

        with col2:
            # End time
            default_end = default_start + timedelta(hours=1)
            if is_edit and reservation:
                default_end = reservation.end_time

            end_date = st.date_input(
                "End Date*",
                value=max(default_end.date(), start_date),
                min_value=start_date,
            )
            end_time = st.time_input(
                "End Time*",
                value=default_end.time(),
            )

        # Combine date and time
        start_datetime = datetime.combine(start_date, start_time)
        end_datetime = datetime.combine(end_date, end_time)

        # Submit buttons
        col1, col2 = st.columns(2)

        with col1:
            submitted = st.form_submit_button(
                "💾 Save Reservation",
                use_container_width=True,
                type="primary",
            )

        with col2:
            cancelled = st.form_submit_button(
                "❌ Cancel",
                use_container_width=True,
            )

        if cancelled:
            if is_edit and reservation:
                st.session_state.pop(f"editing_reservation_{reservation.id}", None)
            st.session_state.pop("show_create_reservation_form", None)
            st.rerun()

        if submitted:
            # Validation
            if not user_id.strip():
                st.error("❌ User ID is required!")
                return

            if not title.strip():
                st.error("❌ Title is required!")
                return

            if end_datetime <= start_datetime:
                st.error("❌ End time must be after start time!")
                return

            # Create/update reservation
            with get_session() as session:
                room_repo = SQLiteRoomRepository(session)
                reservation_repo = SQLiteReservationRepository(session)
                reservation_service = ReservationService(reservation_repo, room_repo)

                try:
                    if is_edit and reservation:
                        # For edit: cancel old and create new (to handle time changes)
                        reservation_service.cancel_reservation(reservation.id)
                        reservation_service.create_reservation(
                            room_id=room_id,
                            user_id=user_id,
                            title=title,
                            start_time=start_datetime,
                            end_time=end_datetime,
                        )
                        st.success("✅ Reservation updated successfully!")
                        st.session_state.pop(
                            f"editing_reservation_{reservation.id}", None
                        )
                    else:
                        # Create new reservation
                        reservation_service.create_reservation(
                            room_id=room_id,
                            user_id=user_id,
                            title=title,
                            start_time=start_datetime,
                            end_time=end_datetime,
                        )
                        st.success("✅ Reservation created successfully!")
                        st.session_state.pop("show_create_reservation_form", None)

                    st.rerun()

                except RoomNotFoundError:
                    st.error("❌ Room not found!")
                except RoomUnavailableError:
                    st.error("❌ Room is not available for the selected time range!")
                except InvalidReservationError as e:
                    st.error(f"❌ Invalid reservation: {e}")
                except Exception as e:
                    st.error(f"❌ Error: {e}")


def _render_reservation_list() -> None:
    """Render the list of all reservations with filtering options."""
    st.subheader("Reservation List")

    # Filters
    col1, col2, col3 = st.columns(3)

    with col1:
        filter_room = st.text_input(
            "🔍 Filter by room",
            placeholder="Room name or ID...",
            help="Filter reservations by room",
        )

    with col2:
        filter_user = st.text_input(
            "🔍 Filter by user",
            placeholder="User ID...",
            help="Filter reservations by user ID",
        )

    with col3:
        status_filter = st.selectbox(
            "Status Filter",
            ["All", "Confirmed", "Cancelled"],
            help="Filter by reservation status",
        )

    # Get reservations and rooms as DTOs
    with get_session() as session:
        room_repo = SQLiteRoomRepository(session)
        reservation_repo = SQLiteReservationRepository(session)
        room_service = RoomService(room_repo, reservation_repo)
        reservation_service = ReservationService(reservation_repo, room_repo)

        # Get all reservations as DTOs (including cancelled for display)
        reservations = reservation_service.get_all_reservations_dto(active_only=False)

        # Get all rooms as DTOs for quick lookup
        all_room_dtos = room_service.get_all_rooms_dto(include_inactive=True)

    # Build room_id -> RoomDTO mapping
    room_map: dict[str, RoomDTO] = {r.id: r for r in all_room_dtos}

    # Apply filters
    filtered_reservations = reservations

    if filter_room:
        filtered_reservations = [
            r for r in filtered_reservations if filter_room.lower() in r.room_id.lower()
        ]

    if filter_user:
        filtered_reservations = [
            r for r in filtered_reservations if filter_user.lower() in r.user_id.lower()
        ]

    if status_filter == "Confirmed":
        filtered_reservations = [
            r for r in filtered_reservations if r.status == "CONFIRMED"
        ]
    elif status_filter == "Cancelled":
        filtered_reservations = [
            r for r in filtered_reservations if r.status == "CANCELLED"
        ]

    # Sort by start time
    filtered_reservations.sort(key=lambda r: r.start_time, reverse=True)

    # Display count
    st.caption(f"Found {len(filtered_reservations)} reservation(s)")

    if not filtered_reservations:
        st.info("No reservations found. Create a new reservation to get started!")
        return

    # Display reservations
    for reservation in filtered_reservations:
        # Get room from pre-built map
        room = room_map.get(reservation.room_id)

        # Check if this reservation is being edited
        if st.session_state.get(f"editing_reservation_{reservation.id}"):
            _render_reservation_form(reservation, is_edit=True)
        else:
            _display_reservation_card(reservation, room)


def render() -> None:
    """Render the reservation management page.

    This is the main entry point for the reservations page.
    It displays the reservation list and provides options to create new reservations.
    """
    st.header("📅 Reservation Management")

    # Create reservation button
    col1, col2 = st.columns([1, 4])
    with col1:
        if st.button(
            "➕ Create New Reservation",
            use_container_width=True,
            type="primary",
        ):
            st.session_state["show_create_reservation_form"] = True
            st.rerun()

    st.markdown("---")

    # Show create form if requested
    if st.session_state.get("show_create_reservation_form"):
        _render_reservation_form()

    # Always show reservation list
    _render_reservation_list()
