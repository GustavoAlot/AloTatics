"""Apply versioned migrations using backend configuration; never print the database URL."""

import sys

from alembic.util.exc import CommandError
from app.core.config import Settings
from app.core.runtime import RuntimeLease
from app.infrastructure.database import Database, migrate
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

database = None
lease = None
try:
    database = Database(Settings().resolved_database_url)
    lease = RuntimeLease(database.engine)
    lease.acquire()
    migrate(database.engine)
    print("AloTactics database migrations are up to date.")
except (SQLAlchemyError, CommandError, ValidationError, ValueError, RuntimeError):
    print(
        "Database migration failed. Check backend database configuration and availability."
    )
    sys.exit(1)
finally:
    if lease is not None:
        lease.close()
    if database is not None:
        database.close()
