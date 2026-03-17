# Use Pydantic v2 for validation

## Status

Accepted

## Context

We need robust data validation with clear error messages throughout the Room Reservation Management System. The system handles:
- Room data (names, capacity, location, amenities)
- Reservation data (dates, times, user information)
- User input from Streamlit forms
- Data exchange between layers

Requirements:
- Automatic validation of data types and constraints
- Clear, user-friendly error messages
- Type safety throughout the codebase
- Easy integration with other tools (SQLModel, FastAPI if needed later)

## Decision

We will use Pydantic v2 for all data models and validation throughout the system.

## Consequences

### Positive

- **Excellent type safety**: Full support for Python type hints with runtime validation
- **Automatic validation**: Validates data automatically on model creation
- **Clear error messages**: Validation errors are descriptive and helpful
- **Integrates with SQLModel**: SQLModel is built on Pydantic v2
- **Performance**: Pydantic v2 is significantly faster than v1 (written in Rust)
- **Serialization**: Easy conversion to/from JSON and dictionaries
- **IDE support**: Excellent autocomplete and type checking in modern IDEs
- **Documentation**: Can generate JSON Schema for API documentation
- **Settings management**: Pydantic Settings for configuration management
- **Ecosystem**: Widely used with extensive documentation and community

### Negative

- **Learning curve**: Advanced features (validators, custom types) require learning
- **Strict by default**: May need to relax some constraints for flexible use cases
- **Validation overhead**: Small performance cost for complex validations
- **Version compatibility**: Need to ensure all dependencies support Pydantic v2
- **Migration from v1**: If coming from v1, there are breaking changes to address

## Alternatives Considered

### Option 1: Python dataclasses

Built-in Python feature for creating data classes.

**Why not chosen:**
- No built-in validation
- No automatic type coercion
- Limited serialization support
- Would require additional validation libraries

### Option 2: Manual validation

Write custom validation functions for each model.

**Why not chosen:**
- Repetitive boilerplate code
- Error-prone and inconsistent
- Harder to maintain
- Reinventing the wheel when Pydantic exists

### Option 3: Marshmallow

A library for object serialization and validation.

**Why not chosen:**
- Less type-safe than Pydantic
- More verbose syntax
- Slower performance
- Pydantic's integration with SQLModel makes it the better choice

### Option 4: attrs

Python library for creating classes without boilerplate.

**Why not chosen:**
- Less validation support out of the box
- Smaller ecosystem compared to Pydantic
- No direct SQLModel integration

### Option 5: Pydantic v1

Previous version of Pydantic.

**Why not chosen:**
- v2 has significant performance improvements
- v2 is the future direction of the project
- SQLModel and other modern tools target v2
- Migration should happen sooner rather than later

## Related Decisions

- [ADR-0002: Use SQLModel as ORM](0002-use-sqlmodel-as-orm.md) - SQLModel is built on Pydantic v2
- [ADR-0003: Use Repository and Service Layer architecture](0003-use-repository-and-service-layer-architecture.md) - Pydantic models used across layers

## Notes

- Use `from __future__ import annotations` for forward references
- Leverage Pydantic's `Field()` for constraints and documentation
- Consider using Pydantic Settings for application configuration
- Document common validation patterns for the team
- Use `model_validator` for complex cross-field validation

---

*Created: 2024-03-17*
