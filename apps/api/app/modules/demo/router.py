from pathlib import Path

from fastapi import APIRouter

from app.modules.demo.schemas import RecordedExample

router = APIRouter(prefix="/api/demo", tags=["demo"])
EXAMPLE = Path(__file__).resolve().parents[2] / "data" / "recorded-coach.json"


@router.get("/coach-example", response_model=RecordedExample)
def example() -> RecordedExample:
    return RecordedExample.model_validate_json(EXAMPLE.read_text(encoding="utf-8"))
