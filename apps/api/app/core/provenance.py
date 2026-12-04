"""Private input lineage. These records never enter provider context or public responses."""

import hashlib
import json
from functools import lru_cache
from pathlib import Path

NORMALIZATION_VERSION = "selected-participant-v1"


def content_hash(value: object) -> str:
    encoded = json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


@lru_cache(maxsize=1)
def source_digest() -> str:
    """Identify the actual code/locks without reading dotenv, private state or Git credentials."""
    api = Path(__file__).resolve().parents[2]
    root = api.parents[1]
    files = sorted([*api.glob("app/**/*.py"), *api.glob("migrations/**/*.py")])
    files.extend([api / "requirements.lock", root / "package-lock.json"])
    digest = hashlib.sha256()
    for path in files:
        if path.is_file():
            digest.update(path.relative_to(root).as_posix().encode())
            digest.update(b"\0")
            # Git normalizes source line endings; Windows/Linux checkouts must agree.
            digest.update(path.read_bytes().replace(b"\r\n", b"\n"))
            digest.update(b"\0")
    return digest.hexdigest()
