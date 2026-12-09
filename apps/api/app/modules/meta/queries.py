from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.provenance import content_hash
from app.infrastructure.database import Database
from app.modules.meta.aggregate import composition_definition
from app.modules.meta.models import MetaGroupRow
from app.modules.meta.query_builder import select_groups
from app.modules.meta.read_models import map_group, outcome
from app.modules.meta.schemas import (
    CoreComparison,
    MetaQuery,
    MetaReport,
    RecentCoreComparison,
    ReferenceMetadata,
    ReferenceSample,
    TraitResolution,
)
from app.modules.meta.scopes import reference_statement
from app.modules.players.catalog import display_name
from app.modules.players.identifiers import name_key, resolve_character
from app.modules.players.schemas import CharacterResolution, Match

LIMITATIONS = [
    "Amostra dos lobbies de jogadores selecionados por PDL no Mestre/Grão-Mestre/Desafiante BR; "
    "não é o meta global nem confirma o elo de cada adversário na data da partida.",
    "Oito quadros do mesmo lobby têm resultados correlacionados. Associação não prova "
    "que um item ou composição causou a colocação.",
    "Composições usam unidade priorizada por itens/estrelas e trait ativa dominante; "
    "são núcleos aproximados, não arquétipos oficiais nem identificação de carry. "
    "units é um exemplo de quadro final observado, não uma formação recomendada.",
    "Estrelas e builds são separadas; menos de vinte observações exige cautela. "
    "Nomes/IDs de itens sem equivalência confirmada podem fragmentar grupos.",
    "Estatísticas são associações entre quadros finais. Variações com/sem unidade não isolam "
    "seu efeito; a unidade priorizada pode ser tanque e não um carry.",
    "Intervalo de média é aproximação normal CR1 por lobby, somente com pelo menos 30 "
    "lobbies contribuintes e variação observada. Não corrige viés de seleção nem múltiplas "
    "comparações; não é probabilidade de uma build ser a melhor.",
]


class MetaQueries:
    def __init__(self, database: Database):
        self.database = database

    @staticmethod
    def resolve_character(
        session: Session,
        snapshot_id: str,
        requested: str,
        set_number: int | None = None,
        patch: str | None = None,
    ) -> CharacterResolution:
        """Resolve only an exact ID or a unique stored display name in this snapshot."""
        row = MetaGroupRow
        scoped = select(row.character_id).where(
            row.snapshot_id == snapshot_id,
            row.view == "champions",
            row.window == "all",
            row.stars == 0,
            row.character_id.is_not(None),
        )
        values = session.execute(
            scoped.add_columns(row.details["label"].as_string()).distinct().limit(4097)
        )
        entries = [
            (identifier, label)
            for identifier, label in values
            if isinstance(identifier, str) and isinstance(label, str)
        ]
        if set_number is not None:
            key = name_key(requested)
            candidates = sorted(
                {
                    identifier
                    for identifier, label in entries
                    if key
                    and key
                    in {
                        name_key(label),
                        name_key(display_name("champion", identifier, set_number, patch)),
                    }
                }
            )
            if candidates:
                # Preserve exact-ID precedence and shared ambiguity handling.
                if requested in {identifier for identifier, _ in entries}:
                    return resolve_character(entries, requested)
                return CharacterResolution(
                    requested=requested,
                    status="resolved_name" if len(candidates) == 1 else "ambiguous",
                    character_id=candidates[0] if len(candidates) == 1 else None,
                    candidate_ids=candidates[:5] if len(candidates) > 1 else [],
                    more_candidates=len(candidates) > 5,
                )
        return resolve_character(entries, requested)

    @staticmethod
    def resolve_trait(
        session: Session,
        snapshot_id: str,
        requested: str,
        set_number: int | None = None,
        patch: str | None = None,
    ) -> TraitResolution:
        row = MetaGroupRow
        values = session.execute(
            select(row.details["trait"].as_string(), row.details["label"].as_string())
            .where(row.snapshot_id == snapshot_id, row.view == "traits", row.window == "all")
            .distinct()
            .limit(513)
        ).all()
        if len(values) > 512:
            raise AppError(
                422, "meta_trait_catalog_limit", "Catálogo de sinergias excedeu o limite."
            )
        exact = next(
            (name for name, _ in values if isinstance(name, str) and name == requested), None
        )
        if exact is not None:
            return TraitResolution(requested=requested, status="exact_id", trait=exact)

        key = name_key(requested)
        candidates = sorted(
            {
                name
                for name, label in values
                if isinstance(name, str)
                and isinstance(label, str)
                and key
                and key
                in {
                    name_key(label),
                    name_key(display_name("trait", name, set_number, patch)) if set_number else "",
                }
            }
        )
        if len(candidates) == 1:
            return TraitResolution(requested=requested, status="resolved_name", trait=candidates[0])
        return TraitResolution(
            requested=requested,
            status="ambiguous" if candidates else "not_found",
            candidate_ids=candidates[:5],
        )

    def report(
        self,
        set_number: int | None,
        patch: str | None,
        query: MetaQuery,
        matches: list[Match] | None = None,
        snapshot_id: str | None = None,
    ) -> MetaReport:
        if query.compare_recent_count is not None and matches is None:
            raise AppError(
                422, "meta_comparison_scope_required", "Compare partidas pelo Coach do perfil."
            )
        with self.database.sessions() as session:
            snapshot = session.scalar(reference_statement(set_number, patch, snapshot_id))
            limitations = list(LIMITATIONS)
            if query.strategy == "reroll":
                limitations.append(
                    "Candidatos de reroll: builds finais de custo 1–3, três estrelas e três "
                    "registros de itens. Não comprovam preservação de juros, nível de rolagem "
                    "ou um arquétipo completo; carregadores e tanques podem aparecer."
                )
            if snapshot is None:
                return MetaReport(
                    status="unavailable",
                    reason="no_compatible_snapshot",
                    query=query,
                    limitations=[
                        "Não há uma referência de alto elo publicada compatível com este set/patch."
                    ],
                )
            sample = ReferenceSample.model_validate(snapshot.payload)
            sample.stale = (datetime.now(UTC) - sample.computed_at).total_seconds() > 21600
            old_games = (datetime.now(UTC) - sample.newest_game_at).total_seconds() > 86400
            if not sample.patch_known:
                limitations.append(
                    "A Riot não identificou o número do patch; esta amostra recente "
                    "não confirma o meta do patch atual."
                )
            if sample.stale:
                limitations.append(
                    "Referência calculada há mais de seis horas; pode estar desatualizada."
                )
            if old_games:
                sample.stale = True
                limitations.append(
                    "O jogo mais recente da amostra tem mais de 24 horas; "
                    "recalcular não torna essas partidas recentes."
                )
            row = MetaGroupRow
            if sample.statistics_version < 3 and query.view in {
                "composition_roles",
                "champion_roles",
                "composition_balance",
            }:
                return MetaReport(
                    status="no_evidence",
                    reason="statistics_not_materialized",
                    query=query,
                    sample=sample,
                    limitations=limitations,
                )
            if sample.statistics_version < 2 and (
                query.view not in {"compositions", "champions", "builds", "items"}
                or query.sort == "bottom_two_rate"
                or query.trait_name is not None
            ):
                return MetaReport(
                    status="no_evidence",
                    reason="statistics_not_materialized",
                    query=query,
                    sample=sample,
                    limitations=limitations,
                )
            if (
                query.composition_key is not None
                and session.get(row, (snapshot.id, "compositions", "all", query.composition_key))
                is None
            ):
                return MetaReport(
                    status="no_evidence",
                    reason="unknown_composition",
                    query=query,
                    sample=sample,
                    limitations=limitations,
                )
            trait_resolution = None
            if query.trait_name is not None:
                trait_resolution = self.resolve_trait(
                    session, snapshot.id, query.trait_name, sample.set_number, sample.patch
                )
                if trait_resolution.trait is None:
                    return MetaReport(
                        status="no_evidence",
                        reason="ambiguous_trait"
                        if trait_resolution.status == "ambiguous"
                        else "unknown_trait",
                        query=query,
                        sample=sample,
                        trait_resolution=trait_resolution,
                        limitations=limitations,
                    )
            resolution = None
            if query.character_id is not None:
                resolution = self.resolve_character(
                    session, snapshot.id, query.character_id, sample.set_number, sample.patch
                )
                if resolution.character_id is None:
                    return MetaReport(
                        status="no_evidence",
                        reason="ambiguous_character"
                        if resolution.status == "ambiguous"
                        else "unknown_character",
                        query=query,
                        sample=sample,
                        character_resolution=resolution,
                        limitations=limitations,
                    )
            if query.cost is not None or query.strategy is not None:
                known_cost = session.scalar(
                    select(row.key)
                    .where(
                        row.snapshot_id == snapshot.id,
                        row.view == query.view,
                        row.cost.is_not(None),
                    )
                    .limit(1)
                )
                if known_cost is None:
                    return MetaReport(
                        status="no_evidence",
                        reason="cost_data_unavailable",
                        query=query,
                        sample=sample,
                        character_resolution=resolution,
                        limitations=limitations,
                    )
            selected, window = select_groups(
                snapshot.id,
                query,
                resolution.character_id if resolution else None,
                trait_resolution.trait if trait_resolution else None,
            )
            if query.sort in {"improvement", "deterioration"}:
                limitations.append(
                    "Tendência compara metades recente e anterior da mesma versão; "
                    "não demonstra efeito causal de balanceamento."
                )
            groups = [
                map_group(session, value, sample, window, query)
                for value in session.scalars(selected)
            ]
            if query.view in {"composition_roles", "champion_roles", "composition_balance"}:
                limitations.append(
                    "Papéis e equilíbrio de itens são heurísticas de equipamento: empates "
                    "são preservados. Não medem dano causado nem demonstram prioridade de itens."
                )
            if not sample.patch_known and sample.statistics_version >= 3:
                limitations.append(
                    "Custo usa o catálogo oficial revisado do mesmo set; o patch da partida "
                    "não foi identificado. Não confirma o custo naquele patch."
                )
            comparison = None
            if query.compare_recent_count is not None and matches is not None:
                compared: list[CoreComparison] = []
                for index, match in enumerate(matches[: query.compare_recent_count], 1):
                    definition = composition_definition(match.units, match.traits, match.set_number)
                    entry = CoreComparison(
                        recent_index=index,
                        core=definition["label"] if definition else None,
                        status="not_observed" if definition else "missing_board",
                    )
                    if (
                        match.set_number != sample.set_number
                        or match.queue_id != sample.queue_id
                        or match.patch != snapshot.patch
                    ):
                        entry.status = "incompatible_scope"
                    elif definition is not None:
                        key = content_hash({"view": "compositions", "definition": definition})
                        observed = session.get(row, (snapshot.id, "compositions", "all", key))
                        if observed is not None:
                            entry.status = (
                                "matched"
                                if observed.count >= query.min_samples
                                else "below_min_samples"
                            )
                            entry.reference = outcome(observed, sample.board_count)
                    compared.append(entry)
                comparison = RecentCoreComparison(
                    requested_count=query.compare_recent_count,
                    analyzed_count=len(compared),
                    matched_count=sum(item.status == "matched" for item in compared),
                    complete=len(compared) == query.compare_recent_count,
                    matches=compared,
                )
            has_evidence = bool(groups or (comparison is not None and comparison.matches))
            unit_count, cost_count = session.execute(
                select(func.count(), func.count(row.cost)).where(
                    row.snapshot_id == snapshot.id,
                    row.view == "champions",
                    row.window == "all",
                    row.stars == 0,
                )
            ).one()
            return MetaReport(
                metadata=ReferenceMetadata(
                    unit_count=unit_count,
                    units_with_reviewed_cost=cost_count,
                    cost_status="unavailable"
                    if not cost_count
                    else "available"
                    if cost_count == unit_count
                    else "partial",
                    cost_scope=("exact_patch" if sample.patch_known else "reviewed_same_set")
                    if cost_count
                    else "unavailable",
                    item_classification="authored_equipment_v1"
                    if sample.set_number == 19
                    else "unavailable",
                ),
                status="ok" if has_evidence else "no_evidence",
                reason=None if has_evidence else "no_groups_meet_filters",
                query=query,
                sample=sample,
                groups=groups,
                character_resolution=resolution,
                trait_resolution=trait_resolution,
                comparison=comparison,
                limitations=limitations,
            )
