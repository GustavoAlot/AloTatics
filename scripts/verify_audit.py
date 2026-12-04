"""Read-only verification of one private execution manifest; never calls external providers."""

import argparse
import json

from app.core.config import Settings
from app.infrastructure.database import Database
from app.modules.activity.audit import verify_execution
from sqlalchemy.exc import SQLAlchemyError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execution-id", required=True)
    args = parser.parse_args()
    database = Database(Settings().resolved_database_url)
    try:
        result = verify_execution(database, args.execution_id)
        print(json.dumps(result))
        return 0 if result["status"] == "verified" else 1
    except (OSError, ValueError, TypeError, KeyError, SQLAlchemyError):
        print(json.dumps({"status": "verification_failed"}))
        return 1
    finally:
        database.close()


if __name__ == "__main__":
    raise SystemExit(main())
