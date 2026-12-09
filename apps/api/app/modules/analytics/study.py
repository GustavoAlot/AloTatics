"""Server-authored post-game exercises over observations the product actually has."""

import re
import unicodedata
from typing import Literal

from pydantic import Field

from app.core.errors import AppError
from app.core.schemas import StrictModel
from app.modules.players.schemas import Match

STUDY_VERSION = "final-observations-v1"
ExerciseId = Literal["inspect_final_board", "compare_final_boards", "review_sample"]


class ExerciseChoice(StrictModel):
    exercise_id: ExerciseId


class StudyExercise(StrictModel):
    exercise_id: ExerciseId
    focus: str
    exercise: str
    success_criterion: str
    duration_minutes: int = Field(ge=5, le=60)


def study_catalog(matches: list[Match]) -> list[StudyExercise]:
    if not matches:
        return []
    result = [
        StudyExercise(
            exercise_id="review_sample",
            focus="Resultados e tamanho da amostra",
            exercise=(
                "Na visão geral, registre a quantidade de partidas, a colocação média e a taxa "
                "de Top 4 do recorte selecionado. Escreva uma observação e um limite dessa amostra."
            ),
            success_criterion=(
                "Registrar os três valores exibidos, uma observação e uma limitação, "
                "sem atribuir causas às colocações."
            ),
            duration_minutes=5,
        )
    ]
    if any(match.units for match in matches):
        result.append(
            StudyExercise(
                exercise_id="inspect_final_board",
                focus="Unidades e itens observados",
                exercise=(
                    "Abra uma partida concluída do recorte. Liste as unidades, suas estrelas "
                    "e os itens equipados que aparecem no quadro final. Registre uma observação "
                    "sem reconstruir as rodadas."
                ),
                success_criterion=(
                    "Produzir uma lista conferível na tela da partida e distinguir "
                    "informação ausente de um item observado."
                ),
                duration_minutes=10,
            )
        )
    if len(matches) >= 2:
        result.append(
            StudyExercise(
                exercise_id="compare_final_boards",
                focus="Comparação de quadros finais",
                exercise=(
                    "Abra duas partidas concluídas do mesmo recorte e registre colocação, "
                    "nível final, estrelas, itens e sinergias visíveis. Observe as versões "
                    "informadas e descreva uma diferença sem concluir sua causa."
                ),
                success_criterion=(
                    "Registrar os dados das duas partidas e uma diferença verificável, "
                    "reconhecendo campos ausentes e diferenças de versão."
                ),
                duration_minutes=15,
            )
        )
    return result


def choose_exercise(choice: ExerciseId, catalog: list[StudyExercise]) -> StudyExercise:
    for exercise in catalog:
        if exercise.exercise_id == choice:
            return exercise
    raise AppError(
        502,
        "ai_invalid_exercise",
        "O exercício escolhido não é compatível com os dados disponíveis.",
    )


def exercise_requested(message: str) -> bool:
    """Conservative intent gate; false negatives simply omit an optional exercise."""
    text = "".join(
        c for c in unicodedata.normalize("NFKD", message.lower()) if not unicodedata.combining(c)
    )
    terms = r"(?:exercicios?|treinos?|treinar|praticar|pratica|tarefas?|plano de estudo)"
    if re.search(rf"\b(?:nao|sem)\b[^.!?]{{0,45}}\b{terms}\b", text):
        return False
    return bool(re.search(rf"\b{terms}\b", text))
