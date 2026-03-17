# Use Repository and Service Layer architecture

## Status

Accepted

## Context

We need a clean separation of concerns and testable code architecture for the Room Reservation Management System. The system requires:
- Clear separation between data access and business logic
- Testable code that can be easily mocked
- Maintainable and extensible codebase
- Ability to swap out data storage implementations (e.g., SQLite for testing, PostgreSQL for production)
- Reusable business logic independent of UI or storage technology

## Decision

We will implement the Repository pattern for data access and a Service layer for business logic.

### Architecture Overview

```
UI Layer (Streamlit)
       |
       v
Service Layer (Business Logic)
       |
       v
Repository Layer (Data Access)
       |
       v
Database (SQLite)
```

**Repository Pattern**: Abstracts data access with interfaces like `RoomRepository` and `ReservationRepository`. Concrete implementations handle the actual database operations.

**Service Layer**: Contains business logic like `ReservationService` and `RoomService`. Services use repositories to access data and enforce business rules.

## Consequences

### Positive

- **High testability**: Repositories can be mocked, making unit tests fast and isolated
- **Clear separation of concerns**: Data access, business logic, and presentation are decoupled
- **Easy to swap implementations**: Can change database or add caching without affecting services
- **Reusable business logic**: Services can be used by different UIs (CLI, web API, etc.)
- **Single responsibility**: Each layer has a clear, focused purpose
- **Maintainability**: Changes in one layer don't cascade to others
- **Parallel development**: Teams can work on different layers independently

### Negative

- **More boilerplate code**: Additional interfaces and abstraction layers require more initial code
- **Additional abstraction layer**: Developers need to understand the layer structure
- **Indirection**: More layers to navigate when tracing code execution
- **Over-engineering risk**: For very simple applications, the extra layers may be unnecessary
- **Learning curve**: Team members need to understand the patterns

## Alternatives Considered

### Option 1: Django-style Active Record

Models contain both data and business logic, with built-in database access.

**Why not chosen:**
- Tightly couples business logic to database
- Harder to test without database
- Less flexibility in swapping storage implementations
- Not suitable for Streamlit-based architecture

### Option 2: Monolithic functions

Put all logic in standalone functions without clear separation.

**Why not chosen:**
- Hard to test in isolation
- Code duplication across the application
- No clear boundaries or responsibilities
- Difficult to maintain as the system grows

### Option 3: Event-driven architecture

Use events and event handlers for all operations.

**Why not chosen:**
- Overkill for the current system complexity
- Adds significant complexity for debugging
- Harder to follow code flow
- Better suited for distributed systems

### Option 4: Clean Architecture / Hexagonal Architecture

More comprehensive separation with ports and adapters.

**Why not chosen:**
- More complex than needed for this system
- Repository + Service pattern provides sufficient separation
- Can evolve toward Clean Architecture if needed

## Related Decisions

- [ADR-0002: Use SQLModel as ORM](0002-use-sqlmodel-as-orm.md) - Repository layer uses SQLModel for data access
- [ADR-0003: Use Pydantic v2 for validation](0004-use-pydantic-v2-for-validation.md) - Models used across layers

## Notes

- Document the repository interfaces clearly for new developers
- Provide in-memory repository implementations for testing
- Consider adding a Unit of Work pattern if transactions become complex
- Keep services stateless when possible for easier testing

---

*Created: 2024-03-17*
