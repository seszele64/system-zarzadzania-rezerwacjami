"""Main application entry point for the Room Reservation Management System.

This module provides the Streamlit application with page navigation
and configuration. It serves as the entry point for the web UI.

Example:
    Run the application:
    $ streamlit run main.py
"""

from __future__ import annotations

import streamlit as st

from database import init_db, seed_data


def initialize_database() -> None:
    """Initialize the database and seed data if needed."""
    try:
        init_db()
        # Seed data on first run - could check if data exists
        # For now, always attempt to seed (SQLite will handle duplicates)
        seed_data()
    except Exception as e:
        st.error(f"Database initialization failed: {e}")


def main() -> None:
    """Main application function with page navigation.

    This function sets up the Streamlit page configuration, handles navigation
    between different pages (Rooms, Reservations, Check Availability), and
    initializes the database on startup.
    """
    # Page configuration
    st.set_page_config(
        page_title="Room Reservation System",
        page_icon="🏢",
        layout="wide",
    )

    # Initialize database on first run
    initialize_database()

    # Main title
    st.title("🏢 Room Reservation Management System")
    st.markdown("---")

    # Sidebar navigation
    with st.sidebar:
        st.header("Navigation")
        page = st.radio(
            "Select Page",
            ["Rooms", "Reservations", "Check Availability"],
            help="Navigate between different sections of the system",
        )

        st.markdown("---")
        st.caption("Room Reservation System v1.0")

    # Render selected page
    if page == "Rooms":
        from ui.pages import rooms

        rooms.render()
    elif page == "Reservations":
        from ui.pages import reservations

        reservations.render()
    elif page == "Check Availability":
        from ui.pages import availability

        availability.render()


if __name__ == "__main__":
    main()
