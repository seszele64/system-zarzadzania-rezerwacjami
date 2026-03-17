# Use SQLModel as ORM

## Status

Accepted

## Context

We need to map Python objects to database tables while maintaining Pydantic validation. The system requires:
- Type-safe database operations
- Data validation before persistence
- Integration with Pydantic models (already chosen for validation)
- Clean, maintainable code for database interactions
- Support for relationships between entities (rooms and reservations)

## Decision

We will use SQLModel as our ORM (Object-Relational Mapping) tool. SQLModel combines SQLAlchemy's database capabilities with Pydantic's validation.

## Consequences

### Positive

- **Single model definition**: Define models once with both Pydantic validation and SQLAlchemy table mapping
- **Native Pydantic integration**: Seamless integration with existing Pydantic v2 models
- **Type safety**: Full type hints and IDE support for database operations
- **Simpler CRUD operations**: Reduced boilerplate for common database operations
- **SQLAlchemy compatibility**: Can drop down to SQLAlchemy for advanced features when needed
- **Async support**: Supports async/await patterns for database operations
- **Modern Python**: Designed for Python 3.7+ with modern type hint patterns

### Negative

- **Less mature**: SQLModel is newer and less mature than SQLAlchemy alone
- **Smaller community**: Fewer resources, tutorials, and Stack Overflow answers compared to SQLAlchemy
- **Advanced features**: Some advanced SQLAlchemy features require dropping to raw SQLAlchemy
- **Dependency**: Adds another dependency to the project (though lightweight)
- **Version compatibility**: Need to ensure compatibility between SQLModel, SQLAlchemy, and Pydantic versions

## Alternatives Considered

### Option 1: SQLAlchemy alone

SQLAlchemy is the most popular Python SQL toolkit and ORM.

**Why not chosen:**
- Requires separate model definitions for database tables and Pydantic validation
- More boilerplate code to maintain two model hierarchies
- SQLModel provides the same power with less code

### Option 2: Raw SQL

Writing SQL queries directly without an ORM.

**Why not chosen:**
- More error-prone and harder to maintain
- No type safety or IDE support for query results
- Manual handling of object-relational mapping
- Security risks with SQL injection if not careful

### Option 3: Django ORM

Django's built-in ORM from the Django web framework.

**Why not chosen:**
- Requires bringing in the entire Django framework
- Overkill for a Streamlit-based application
- Not designed to work outside Django's ecosystem

### Option 4: Peewee

A simple and small ORM for Python.

**Why not chosen:**
- No native Pydantic integration
- Smaller feature set compared to SQLAlchemy
- Less type safety compared to SQLModel

## Related Decisions

- [ADR-0001: Use SQLite as database](0001-use-sqlite-as-database.md) - SQLModel works well with SQLite
- [ADR-0004: Use Pydantic v2 for validation](0004-use-pydantic-v2-for-validation.md) - SQLModel integrates with Pydantic v2

## Notes

- Monitor SQLModel's development and community growth
- Keep SQLAlchemy knowledge available for advanced use cases
- Document any workarounds needed for SQLModel limitations

---

*Created: 2024-03-17*
