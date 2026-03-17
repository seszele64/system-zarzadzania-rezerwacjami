# Use SQLite as database

## Status

Accepted

## Context

We need a data persistence layer for storing rooms and reservations in the Room Reservation Management System. The system must persist data between application restarts and support basic CRUD operations for rooms and reservations.

Key requirements:
- Simple deployment and configuration
- Sufficient for expected load (small to medium office environment)
- Easy backup and portability
- Support for relational data (rooms have reservations)
- No external dependencies for development

## Decision

We will use SQLite as the database for development and small-scale deployment.

## Consequences

### Positive

- **Zero configuration**: SQLite requires no server setup or configuration files
- **Single file**: The entire database is stored in one file, making it easy to backup, copy, and version control
- **Sufficient for expected load**: For small to medium office environments with moderate concurrent usage, SQLite's performance is adequate
- **No external dependencies**: No need to install or maintain a separate database server
- **Cross-platform**: Works consistently across different operating systems
- **Transactional integrity**: Supports ACID transactions for data reliability
- **Python standard library support**: `sqlite3` module is included in Python standard library

### Negative

- **Limited concurrent writes**: SQLite handles concurrent reads well but has limitations on concurrent write operations
- **No user management**: Lacks built-in user authentication and access control
- **Scaling limitations**: May need migration to PostgreSQL when scaling beyond small deployments
- **No network access**: Database is file-based, limiting distributed architectures
- **Limited advanced features**: Missing some advanced database features like stored procedures, complex triggers

## Alternatives Considered

### Option 1: PostgreSQL

PostgreSQL is a powerful, open-source relational database with excellent performance and features.

**Why not chosen:**
- Overkill for initial development and small deployments
- Requires additional setup and maintenance
- Adds complexity to development environment setup
- May be considered for future scaling phase

### Option 2: MongoDB

MongoDB is a document-based NoSQL database with flexible schema.

**Why not chosen:**
- Relational data model fits better for rooms and reservations
- No need for schema flexibility in this domain
- SQLite's simplicity outweighs MongoDB's benefits for this use case

### Option 3: File-based JSON

Storing data in JSON files on disk.

**Why not chosen:**
- No transactional support
- Manual handling of concurrent access
- No query language support
- SQLite provides better data integrity and query capabilities

## Related Decisions

- [ADR-0002: Use SQLModel as ORM](0002-use-sqlmodel-as-orm.md) - SQLModel works well with SQLite

## Notes

- Migration path to PostgreSQL should be considered if the system needs to scale
- SQLite is appropriate for the MVP and early production phases
- Consider implementing database abstraction to ease future migration

---

*Created: 2024-03-17*
