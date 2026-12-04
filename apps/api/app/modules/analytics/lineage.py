from app.core.provenance import NORMALIZATION_VERSION, content_hash, source_digest
from app.modules.players.schemas import Match


def input_manifest(
    matches: list[Match],
    limit: int,
    *,
    context: object,
    instruction: str,
    schema: object,
) -> dict[str, object]:
    references = [
        {"match_id": match.id, "sha256": content_hash(match.model_dump(mode="json"))}
        for match in matches[: limit * 2]
    ]
    return {
        "version": 1,
        "interpretation_version": NORMALIZATION_VERSION,
        "source_digest": source_digest(),
        "context_hash": content_hash(context),
        "instruction_hash": content_hash(instruction),
        "schema_hash": content_hash(schema),
        "recent": references[:limit],
        "previous": references[limit:],
    }
