"""Demo script showcasing Room Reservation Management System use cases.

This script demonstrates the complete functionality of the Room Reservation
Management System by running through realistic use cases including:
- Room management (CRUD operations)
- Reservation creation and conflict detection
- Availability checking
- Reservation cancellation

The script uses an in-memory SQLite database for isolation and provides
verbose output showing each operation and its results.

Usage:
    python demo_use_cases.py

Output:
    Step-by-step demonstration of system capabilities with clear success/failure
    messages and data summaries.
"""

from __future__ import annotations

import os
import sys
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING

# Ensure we can import from the project root
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import get_engine, get_session, init_db
from models.exceptions import (
    InvalidReservationError,
    RoomNotFoundError,
    RoomReservationError,
    RoomUnavailableError,
)
from repositories import SQLiteReservationRepository, SQLiteRoomRepository
from services import ReservationService, RoomService

if TYPE_CHECKING:
    from models import Reservation, Room


def print_header(title: str, char: str = "=") -> None:
    """Print a formatted section header.

    Args:
        title: The header title to display.
        char: The character used for the border. Defaults to "=".
    """
    width = 70
    print(f"\n{char * width}")
    print(f" {title}")
    print(f"{char * width}\n")


def print_subheader(title: str) -> None:
    """Print a subsection header.

    Args:
        title: The subsection title to display.
    """
    print(f"\n{'─' * 60}")
    print(f"► {title}")
    print(f"{'─' * 60}\n")


def print_success(message: str) -> None:
    """Print a success message with formatting.

    Args:
        message: The success message to display.
    """
    print(f"  ✓ {message}")


def print_error(message: str) -> None:
    """Print an error message with formatting.

    Args:
        message: The error message to display.
    """
    print(f"  ✗ ERROR: {message}")


def print_info(message: str) -> None:
    """Print an info message with indentation.

    Args:
        message: The info message to display.
    """
    print(f"    {message}")


def print_room(room: Room) -> None:
    """Print room details in a formatted way.

    Args:
        room: The room to display.
    """
    amenities = ", ".join(room.amenities) if room.amenities else "None"
    print(f"    📍 {room.name}")
    print(f"       ID: {room.id}")
    print(f"       Capacity: {room.capacity} people")
    print(f"       Location: {room.location}")
    print(f"       Amenities: {amenities}")
    print(f"       Status: {room.status.value}")
    print()


def print_reservation(reservation: Reservation, room_name: str = "") -> None:
    """Print reservation details in a formatted way.

    Args:
        reservation: The reservation to display.
        room_name: Optional room name for context.
    """
    room_info = f" ({room_name})" if room_name else ""
    print(f"    📅 {reservation.title}{room_info}")
    print(f"       ID: {reservation.id}")
    print(f"       Room: {reservation.room_id}")
    print(f"       User: {reservation.user_id}")
    print(
        f"       Time: {format_datetime(reservation.start_time)} - {format_time(reservation.end_time)}"
    )
    print(f"       Status: {reservation.status}")
    print()


def format_datetime(dt: datetime) -> str:
    """Format datetime for display.

    Args:
        dt: The datetime to format.

    Returns:
        Formatted datetime string.
    """
    return dt.strftime("%Y-%m-%d %H:%M")


def format_time(dt: datetime) -> str:
    """Format time for display.

    Args:
        dt: The datetime to format time from.

    Returns:
        Formatted time string.
    """
    return dt.strftime("%H:%M")


class DemoRunner:
    """Runner class that executes and displays all demo use cases."""

    def __init__(self, database_url: str = "sqlite:///:memory:") -> None:
        """Initialize the demo runner with database connection.

        Args:
            database_url: SQLite database URL. Defaults to in-memory database.
        """
        self.database_url = database_url
        self.engine = get_engine(database_url)
        init_db(database_url)

        # Initialize services
        self.session = get_session(database_url).__enter__()
        room_repo = SQLiteRoomRepository(self.session)
        reservation_repo = SQLiteReservationRepository(self.session)

        self.room_service = RoomService(room_repo)
        self.reservation_service = ReservationService(reservation_repo, room_repo)

        # Track created entities for reference
        self.rooms: list[Room] = []
        self.reservations: list[Reservation] = []

    def cleanup(self) -> None:
        """Clean up resources."""
        self.session.close()

    def run_all(self) -> None:
        """Execute all demo use cases in sequence."""
        try:
            self.demo_room_management()
            self.demo_reservation_creation()
            self.demo_availability_checking()
            self.demo_reservation_management()
            self.demo_error_handling()
            self.demo_final_summary()
        finally:
            self.cleanup()

    def demo_room_management(self) -> None:
        """Demonstrate room CRUD operations."""
        print_header("USE CASE 1: ROOM MANAGEMENT")

        # Create sample rooms
        print_subheader("Creating 3 Sample Rooms")

        rooms_data = [
            {
                "name": "Conference Room A",
                "capacity": 20,
                "location": "Floor 1, East Wing",
                "amenities": ["projector", "whiteboard", "video_conference"],
            },
            {
                "name": "Meeting Room B",
                "capacity": 10,
                "location": "Floor 1, West Wing",
                "amenities": ["whiteboard", "tv_screen"],
            },
            {
                "name": "Huddle Space C",
                "capacity": 6,
                "location": "Floor 2, North Wing",
                "amenities": ["whiteboard", "phone"],
            },
        ]

        for room_data in rooms_data:
            room = self.room_service.create_room(**room_data)
            self.rooms.append(room)
            print_success(f"Created room: {room.name} (ID: {room.id})")
            print_info(f"Capacity: {room.capacity}, Location: {room.location}")

        # List all rooms
        print_subheader("Listing All Rooms")
        all_rooms = self.room_service.get_all_rooms()
        print_info(f"Total rooms: {len(all_rooms)}\n")
        for room in all_rooms:
            print_room(room)

        # Update a room
        print_subheader("Updating Room Capacity")
        room_to_update = self.rooms[1]  # Meeting Room B
        print_info(
            f"Updating '{room_to_update.name}' capacity from {room_to_update.capacity} to 12"
        )

        updated_room = self.room_service.update_room(
            room_to_update.id,
            capacity=12,
        )
        print_success(f"Updated room capacity to {updated_room.capacity}")

        # Show room details
        print_subheader("Showing Room Details")
        room_details = self.room_service.get_room(self.rooms[0].id)
        if room_details:
            print_info("Room details retrieved:")
            print_room(room_details)

    def demo_reservation_creation(self) -> None:
        """Demonstrate creating reservations."""
        print_header("USE CASE 2: RESERVATION CREATION")

        # Use tomorrow for reservations to avoid past-time issues
        tomorrow = datetime.now().replace(
            hour=9, minute=0, second=0, microsecond=0
        ) + timedelta(days=1)

        print_subheader("Creating Reservations for Different Rooms")

        reservations_data = [
            {
                "room_id": self.rooms[0].id,
                "user_id": "user-001",
                "start_time": tomorrow + timedelta(hours=1),
                "end_time": tomorrow + timedelta(hours=2),
                "title": "Team Standup",
            },
            {
                "room_id": self.rooms[1].id,
                "user_id": "user-002",
                "start_time": tomorrow + timedelta(hours=2, minutes=30),
                "end_time": tomorrow + timedelta(hours=4),
                "title": "Project Planning",
            },
            {
                "room_id": self.rooms[2].id,
                "user_id": "user-003",
                "start_time": tomorrow + timedelta(hours=3),
                "end_time": tomorrow + timedelta(hours=4, minutes=30),
                "title": "Client Presentation",
            },
        ]

        for res_data in reservations_data:
            try:
                reservation = self.reservation_service.create_reservation(**res_data)
                self.reservations.append(reservation)
                room = self.room_service.get_room(res_data["room_id"])
                room_name = room.name if room else "Unknown"
                print_success(f"Created reservation: {reservation.title}")
                print_info(f"Room: {room_name}")
                print_info(
                    f"Time: {format_datetime(reservation.start_time)} - {format_time(reservation.end_time)}\n"
                )
            except RoomReservationError as e:
                print_error(str(e))

    def demo_availability_checking(self) -> None:
        """Demonstrate availability checking."""
        print_header("USE CASE 3: AVAILABILITY CHECKING")

        tomorrow = datetime.now().replace(
            hour=9, minute=0, second=0, microsecond=0
        ) + timedelta(days=1)

        # Check availability for Conference Room A
        print_subheader("Checking Availability for Conference Room A")

        check_start = tomorrow + timedelta(hours=1)
        check_end = tomorrow + timedelta(hours=5)

        print_info(
            f"Checking time range: {format_datetime(check_start)} - {format_time(check_end)}\n"
        )

        # Get room reservations
        room_reservations = self.reservation_service.get_reservations_by_room(
            self.rooms[0].id,
            active_only=True,
        )

        print(f"    Booked slots ({len(room_reservations)}):")
        for res in room_reservations:
            print(
                f"      • {format_datetime(res.start_time)} - {format_time(res.end_time)}: {res.title}"
            )

        # Check available rooms for a time slot
        print_subheader("Finding Available Rooms for Time Slot")
        slot_start = tomorrow + timedelta(hours=5)
        slot_end = tomorrow + timedelta(hours=6)

        print_info(
            f"Time slot: {format_datetime(slot_start)} - {format_time(slot_end)}\n"
        )

        available_rooms = self.reservation_service.get_available_rooms(
            slot_start, slot_end
        )
        print_success(f"Found {len(available_rooms)} available rooms:")
        for room in available_rooms:
            print_info(f"  • {room.name} (capacity: {room.capacity})")

    def demo_reservation_management(self) -> None:
        """Demonstrate reservation management operations."""
        print_header("USE CASE 4: RESERVATION MANAGEMENT")

        # List all reservations
        print_subheader("Listing All Reservations")
        all_reservations = self.reservation_service.get_all_reservations(
            active_only=True
        )
        print_info(f"Total active reservations: {len(all_reservations)}\n")

        for reservation in all_reservations:
            room = self.room_service.get_room(reservation.room_id)
            room_name = room.name if room else "Unknown"
            print_reservation(reservation, room_name)

        # Cancel a reservation
        if self.reservations:
            print_subheader("Cancelling a Reservation")
            res_to_cancel = self.reservations[0]
            print_info(f"Cancelling: {res_to_cancel.title}")
            print_info(f"ID: {res_to_cancel.id}\n")

            cancelled = self.reservation_service.cancel_reservation(res_to_cancel.id)
            print_success(f"Reservation cancelled successfully")
            print_info(f"New status: {cancelled.status}")

            # Show updated reservation count
            print_subheader("Updated Reservation List")
            updated_reservations = self.reservation_service.get_all_reservations(
                active_only=True
            )
            print_info(f"Remaining active reservations: {len(updated_reservations)}")

            # Show availability after cancellation
            print_subheader("Availability After Cancellation")
            available = self.reservation_service.get_available_rooms(
                cancelled.start_time,
                cancelled.end_time,
            )
            print_info(f"Rooms now available for cancelled time slot: {len(available)}")
            for room in available:
                print_info(f"  • {room.name}")

    def demo_error_handling(self) -> None:
        """Demonstrate error handling for edge cases."""
        print_header("USE CASE 5: ERROR HANDLING")

        tomorrow = datetime.now().replace(
            hour=9, minute=0, second=0, microsecond=0
        ) + timedelta(days=1)

        # Try to create overlapping reservation
        print_subheader("Attempting Overlapping Reservation (Should Fail)")

        # First, create a reservation
        existing_res = self.reservation_service.create_reservation(
            room_id=self.rooms[0].id,
            user_id="user-test",
            start_time=tomorrow + timedelta(hours=10),
            end_time=tomorrow + timedelta(hours=11),
            title="Existing Meeting",
        )
        print_success(f"Created blocking reservation: {existing_res.title}")
        print_info(
            f"Time: {format_datetime(existing_res.start_time)} - {format_time(existing_res.end_time)}\n"
        )

        # Now try to create an overlapping one
        print_info("Attempting to create overlapping reservation...")
        try:
            overlapping_res = self.reservation_service.create_reservation(
                room_id=self.rooms[0].id,
                user_id="user-conflict",
                start_time=tomorrow + timedelta(hours=10, minutes=30),
                end_time=tomorrow + timedelta(hours=11, minutes=30),
                title="Conflicting Meeting",
            )
            print_error("Should have failed but reservation was created!")
        except RoomUnavailableError as e:
            print_success(f"Correctly prevented double-booking!")
            print_info(f"Error: {e}")

        # Try invalid time range
        print_subheader("Attempting Invalid Time Range (Should Fail)")
        print_info(
            "Attempting to create reservation with end time before start time..."
        )
        try:
            invalid_res = self.reservation_service.create_reservation(
                room_id=self.rooms[0].id,
                user_id="user-test",
                start_time=tomorrow + timedelta(hours=3),
                end_time=tomorrow + timedelta(hours=2),
                title="Invalid Meeting",
            )
            print_error("Should have failed but reservation was created!")
        except (InvalidReservationError, RoomReservationError) as e:
            print_success(f"Correctly rejected invalid time range!")
            print_info(f"Error: {e}")

        # Try non-existent room
        print_subheader("Attempting Reservation for Non-Existent Room (Should Fail)")
        print_info(
            "Attempting to create reservation for room ID 'non-existent-room'..."
        )
        try:
            nonexistent_res = self.reservation_service.create_reservation(
                room_id="non-existent-room",
                user_id="user-test",
                start_time=tomorrow + timedelta(hours=5),
                end_time=tomorrow + timedelta(hours=6),
                title="Invalid Room Meeting",
            )
            print_error("Should have failed but reservation was created!")
        except RoomNotFoundError as e:
            print_success(f"Correctly rejected non-existent room!")
            print_info(f"Error: {e}")

    def demo_final_summary(self) -> None:
        """Print a final summary of the demo."""
        print_header("DEMO SUMMARY")

        # Final counts
        total_rooms = len(self.room_service.get_all_rooms(include_inactive=True))
        active_rooms = len(self.room_service.get_all_rooms(include_inactive=False))
        total_reservations = len(
            self.reservation_service.get_all_reservations(active_only=False)
        )
        active_reservations = len(
            self.reservation_service.get_all_reservations(active_only=True)
        )

        print_subheader("Final System State")
        print_info(f"Total rooms in system: {total_rooms}")
        print_info(f"Active rooms: {active_rooms}")
        print_info(f"Total reservations: {total_reservations}")
        print_info(f"Active reservations: {active_reservations}")

        print_subheader("Demo Completed Successfully!")
        print_info("The Room Reservation Management System has demonstrated:")
        print_info("  ✓ Room creation and management")
        print_info("  ✓ Reservation creation with conflict detection")
        print_info("  ✓ Availability checking")
        print_info("  ✓ Reservation cancellation")
        print_info("  ✓ Comprehensive error handling")
        print()


def main() -> None:
    """Main entry point for the demo script."""
    print_header("ROOM RESERVATION MANAGEMENT SYSTEM - DEMO", "█")
    print("This script demonstrates the complete functionality of the")
    print("Room Reservation Management System using an in-memory SQLite database.")
    print()

    # Create and run demo
    demo = DemoRunner()
    demo.run_all()

    print_header("THANK YOU FOR RUNNING THE DEMO!", "█")


if __name__ == "__main__":
    main()
