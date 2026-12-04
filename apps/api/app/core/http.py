import math
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime


def retry_seconds(header: str | None) -> int:
    if header is None:
        return 30
    try:
        delay = float(header)
        if not math.isfinite(delay):
            return 30
        return max(1, math.ceil(delay))
    except ValueError:
        try:
            date = parsedate_to_datetime(header)
            if date.tzinfo is None:
                date = date.replace(tzinfo=UTC)
            return max(1, math.ceil((date - datetime.now(UTC)).total_seconds()))
        except (ValueError, TypeError, OverflowError):
            return 30
