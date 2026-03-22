# Room Reservation Management System

A Python-based room reservation management system that enables users to manage meeting rooms, create reservations, and check room availability through a Streamlit-based web interface.

## Features

- **Room Management**: Add, update, and delete meeting rooms with capacity tracking
- **Reservation System**: Create, view, and cancel room reservations
- **Availability Checking**: Find available rooms for specific time slots
- **Concurrency Control**: Prevent double bookings with exclusive transaction locking
- **Optimistic Locking**: Handle concurrent updates to room data

## Prerequisites

- Python 3.10 or higher
- [uv](https://github.com/astral-sh/uv) package manager (recommended) or pip

## Installation

1. **Clone the repository**

   ```bash
   cd system-zarzadzania-rezerwacjami
   ```

2. **Create a virtual environment**

   ```bash
   uv venv
   ```

3. **Activate the virtual environment**

   ```bash
   # Linux/macOS
   source .venv/bin/activate

   # Windows
   .venv\Scripts\activate
   ```

4. **Install dependencies**

   ```bash
   uv pip install -r requirements.txt
   ```

## Running the Application

Start the Streamlit web interface:

```bash
streamlit run main.py
```

The application will open in your default browser at `http://localhost:8501`.

### Command-Line Options

```bash
# Run on custom port
streamlit run main.py --server.port 8502

# Run in headless mode (for CI/CD)
streamlit run main.py --server.headless true
```

## Running Tests

The project has **128 tests** covering unit, integration, and concurrency scenarios.

Run the full test suite with coverage report:

```bash
pytest --cov=. --cov-report=html --cov-report=term
```

Run tests with shorter traceback:

```bash
pytest --tb=short
```

Run tests verbosely:

```bash
pytest -v
```

Run a specific test file:

```bash
pytest tests/test_models/test_room.py -v
```

Run tests matching a pattern:

```bash
pytest -k "test_room"
```

## Code Quality

### Linting with Ruff

Check for linting issues:

```bash
ruff check .
```

Auto-fix issues where possible:

```bash
ruff check . --fix
```

### Type Checking with MyPy

Run type checker on all Python files:

```bash
mypy .
```

Run in strict mode:

```bash
mypy . --strict
```

### Formatting

Format code with Ruff:

```bash
ruff format .
```

## Project Structure

```
system-zarzadzania-rezerwacjami/
├── main.py                      # Application entry point
├── requirements.txt             # Project dependencies
├── pyproject.toml               # Project configuration
├── AGENTS.md                    # Developer guidelines
│
├── models/                      # Domain models
│   ├── room.py                 # Room model
│   ├── reservation.py          # Reservation model
│   └── exceptions.py           # Custom exceptions
│
├── repositories/               # Data access layer
│   ├── room_repository.py      # Room data access
│   └── reservation_repository.py
│
├── services/                    # Business logic layer
│   ├── room_service.py         # Room management
│   └── reservation_service.py  # Reservation management
│
├── ui/                          # Streamlit interface
│   ├── pages/
│   │   ├── rooms.py            # Room management page
│   │   ├── reservations.py     # Reservation page
│   │   └── availability.py     # Availability check page
│   └── components/
│
├── database.py                  # Database initialization
│
├── examples/                    # Demo scripts and examples
│   ├── demo_use_cases.py      # Comprehensive system demo
│   └── README.md              # Demo documentation
│
└── tests/                       # Test suite (128 tests)
```

## Usage Guide

### Rooms Page

- **View Rooms**: See all active meeting rooms with their capacity, location, and amenities
- **Add Room**: Create new rooms with name, capacity, location, and optional amenities
- **Edit Room**: Modify existing room details (name, capacity, location, amenities)
- **Delete Room**: Soft-delete rooms (marks as inactive, preserves reservation history)

### Reservations Page

- **View Reservations**: See all confirmed reservations with details
- **Create Reservation**: Book a room for a specific time slot with a title
- **Cancel Reservation**: Cancel existing reservations
- **Conflict Detection**: System prevents double-booking the same time slot

### Check Availability Page

- **Find Available Rooms**: Select date and time range to see which rooms are free
- **Filter by Capacity**: Filter rooms by minimum capacity needed
- **Filter by Amenities**: Filter rooms by available amenities (projector, whiteboard, etc.)

## Examples

A comprehensive demo script is available in the `examples/` directory that showcases all system features:

- Room management (create, update, delete)
- Reservation creation and cancellation
- Availability checking
- Error handling scenarios
- Concurrency demonstration

Run the demo:

```bash
python examples/demo_use_cases.py
```

See [examples/README.md](./examples/README.md) for details.

## Architecture

The system follows a layered architecture with a comprehensive test suite (128 tests covering unit, integration, and concurrency scenarios):

1. **Models**: Domain entities with Pydantic validation (Room, Reservation)
2. **Repositories**: Data access layer using SQLModel/SQLite
3. **Services**: Business logic with concurrency control
4. **UI**: Streamlit-based web interface

### Concurrency Handling

The system handles concurrent bookings through:
- **Exclusive Transactions**: Pessimistic locking using SQLite's `BEGIN EXCLUSIVE`
- **Retry Logic**: Automatic retry with exponential backoff for database lock errors
- **Optimistic Locking**: Version field for concurrent room updates

## Development

See [AGENTS.md](./AGENTS.md) for detailed coding standards, testing guidelines, and development workflows.

## Documentation

- **[AGENTS.md](./AGENTS.md)** - Developer guidelines, coding standards, and testing guidelines
- **[openspec/](./openspec/)** - OpenSpec specifications for room, reservation, and availability features
- **[examples/](./examples/)** - Demo scripts and usage examples

## License

This project is for educational purposes.

