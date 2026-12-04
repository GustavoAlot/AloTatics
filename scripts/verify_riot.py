"""Explicit, private live check. Reads the key locally; never prints credentials or raw responses."""

import argparse
import asyncio
import json
import logging

from app.core.errors import AppError
from app.main import create_app
from app.modules.players.schemas import SyncRequest


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-name", required=True)
    parser.add_argument("--tag-line", required=True)
    parser.add_argument("--limit", type=int, choices=[10, 20, 50], default=10)
    args = parser.parse_args()
    logging.getLogger("alembic").setLevel(logging.WARNING)
    application = create_app()
    async with application.router.lifespan_context(application):
        result = await application.state.sync_service.sync(
            SyncRequest(
                provider="riot",
                game_name=args.game_name,
                tag_line=args.tag_line,
                limit=args.limit,
            )
        )
        print(
            json.dumps(
                {
                    "status": "ok",
                    "source": result.player.source,
                    "new_matches": result.new_matches,
                    "stored_matches": result.total_matches,
                    "cached": result.cached,
                },
                ensure_ascii=False,
            )
        )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(asyncio.run(main()))
    except AppError as error:
        print(
            json.dumps(
                {
                    "status": "error",
                    "code": error.code,
                    "message": error.message,
                    "retry_after": error.retry_after,
                },
                ensure_ascii=False,
            )
        )
        raise SystemExit(1) from None
