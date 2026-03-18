# Examples

This directory contains example scripts demonstrating how to use the Room Reservation Management System.

## demo_use_cases.py

A comprehensive demo script showcasing all system features:

- Room management (CRUD operations)
- Reservation creation with conflict detection
- Availability checking
- Reservation cancellation
- Error handling

### Running the Demo

```bash
# Activate virtual environment
source .venv/bin/activate

# Run the demo
python examples/demo_use_cases.py
```

The demo uses an in-memory SQLite database, so no setup is required.
