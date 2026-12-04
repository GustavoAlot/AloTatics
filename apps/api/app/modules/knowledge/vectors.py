import math

from app.core.errors import AppError


def normalize(vector: list[float], dimensions: int) -> list[float]:
    if len(vector) != dimensions or not all(math.isfinite(value) for value in vector):
        raise AppError(502, "embedding_invalid_vector", "O embedding retornado é incompatível.")
    norm = math.sqrt(sum(value * value for value in vector))
    if not norm or not math.isfinite(norm):
        raise AppError(502, "embedding_invalid_vector", "O embedding retornado é incompatível.")
    return [value / norm for value in vector]
