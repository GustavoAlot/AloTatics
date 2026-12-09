"use client";
import { useEffect, useState } from "react";
import { usePlayer } from "@/features/players/player-provider";
import { GameAsset } from "@/features/game-assets/game-asset";
import {
  fetchPatterns,
  rankHistorySchema,
  type PatternReport,
} from "@/features/analytics/patterns";
import { request } from "@/shared/http";
import { date, number } from "@/shared/format";
import { displayPatch } from "@/shared/presentation";

export function PatternsView() {
  const { dashboard, configuration, filters } = usePlayer();
  const [population, setPopulation] = useState<PatternReport["population"]>("profile");
  const [view, setView] = useState<PatternReport["view"]>("unit_builds");
  const [data, setData] = useState<PatternReport | null>(null);
  const [ranks, setRanks] = useState<{ label: string; observed_at: string }[]>([]);
  const [error, setError] = useState("");
  useEffect(() => {
    if (!dashboard || configuration?.mode !== "local") return;
    const controller = new AbortController();
    let active = true;
    fetchPatterns(dashboard.player.id, filters, population, view, controller.signal)
      .then((result) => {
        if (active) {
          setData(result);
          setError("");
        }
      })
      .catch((caught) => {
        if (active) {
          setData(null);
          setError(
            caught instanceof Error ? caught.message : "Não foi possível consultar os padrões.",
          );
        }
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, [dashboard, filters, population, view, configuration?.mode]);
  useEffect(() => {
    if (!dashboard || configuration?.mode !== "local") return;
    const controller = new AbortController();
    let active = true;
    request(
      `/api/players/${encodeURIComponent(dashboard.player.id)}/rank-history`,
      rankHistorySchema,
      { signal: controller.signal },
    )
      .then((result) => {
        if (active) setRanks(result.slice(0, 5));
      })
      .catch(() => {
        if (active) setRanks([]);
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, [dashboard, configuration?.mode]);
  if (!dashboard || configuration?.mode !== "local") return null;
  // Never render a previous selection as if it answered the current filters.
  const current = data?.population === population && data.view === view ? data : null;
  return (
    <section className="panel observed-patterns">
      <div className="panel-heading">
        <h2>Padrões dos quadros finais</h2>
      </div>
      <div className="patterns-body">
        <div className="patterns-controls">
          <label>
            Amostra
            <select
              value={population}
              onChange={(event) => {
                setData(null);
                setPopulation(event.target.value as PatternReport["population"]);
              }}
            >
              <option value="profile">Meu histórico</option>
              <option value="collected_lobbies">Lobbies coletados</option>
            </select>
          </label>
          <label>
            Agrupar por
            <select
              value={view}
              onChange={(event) => {
                setData(null);
                setView(event.target.value as PatternReport["view"]);
              }}
            >
              <option value="unit_builds">Campeão, estrelas e itens</option>
              <option value="formations">Formação final</option>
              <option value="levels">Nível final</option>
            </select>
          </label>
        </div>
        <p className="chart-caption">
          Associações na amostra local, ordenadas por frequência. Não representam as melhores builds
          do meta nem provam a causa de uma vitória.
        </p>
        {error && <p role="alert">{error}</p>}
        {!current && !error && <p role="status">Consultando resultados…</p>}
        {current && (
          <>
            <p>
              <strong>
                {current.game_count} partidas · {current.board_count} quadros finais
              </strong>
              {current.source === "demo" && " · Dados fictícios"}
            </p>
            {population === "collected_lobbies" && (
              <p className="chart-caption">
                Até 500 lobbies consultados, com os mesmos filtros de set, fila e patch. Cada lobby
                reúne oito resultados relacionados e inclui o jogador pesquisado.
              </p>
            )}
            {current.groups.length > 0 ? (
              <div
                className="table-scroll"
                role="region"
                aria-label="Tabela de padrões observados"
                tabIndex={0}
              >
                <table className="group-table patterns-table">
                  <caption className="sr-only">
                    Resultados observados por grupo. Menos de dez resultados indicam uma amostra
                    pequena.
                  </caption>
                  <thead>
                    <tr>
                      <th scope="col">{view === "levels" ? "Nível" : "Quadro observado"}</th>
                      <th scope="col">Resultados</th>
                      <th scope="col">Média</th>
                      <th scope="col">Top 4</th>
                      <th scope="col">1º lugar</th>
                    </tr>
                  </thead>
                  <tbody>
                    {current.groups.map((group) => {
                      const scope = {
                        set_number: group.set_number,
                        patch: group.patch,
                        demo: current.source === "demo",
                      };
                      return (
                        <tr key={group.key}>
                          <td>
                            <div className="pattern-group">
                              {group.character_id && (
                                <>
                                  <div className="pattern-unit">
                                    <GameAsset
                                      kind="champion"
                                      id={group.character_id}
                                      scope={scope}
                                    />
                                    <span className="pattern-stars">{group.stars}★</span>
                                  </div>
                                  <div className="pattern-items">
                                    {(group.item_names.length
                                      ? group.item_names
                                      : group.item_ids.map((id) => `ID ${id}`)
                                    ).map((id, index) => (
                                      <GameAsset
                                        key={`${id}-${index}`}
                                        kind="item"
                                        id={id}
                                        scope={scope}
                                      />
                                    ))}
                                    {!group.item_names.length && !group.item_ids.length && (
                                      <small>Sem itens registrados</small>
                                    )}
                                  </div>
                                </>
                              )}
                              {view === "formations" && (
                                <>
                                  <div className="pattern-roster">
                                    {group.roster.map((id, index) => (
                                      <GameAsset
                                        key={`${id}-${index}`}
                                        kind="champion"
                                        id={id}
                                        scope={scope}
                                      />
                                    ))}
                                  </div>
                                  <div className="pattern-items">
                                    {group.active_traits.map((trait) => {
                                      const split = trait.lastIndexOf(":");
                                      return (
                                        <span className="pattern-trait" key={trait}>
                                          <GameAsset
                                            kind="trait"
                                            id={trait.slice(0, split)}
                                            scope={scope}
                                          />{" "}
                                          · faixa {trait.slice(split + 1)}
                                        </span>
                                      );
                                    })}
                                  </div>
                                </>
                              )}
                              {group.level !== null && <strong>Nível {group.level}</strong>}
                              {group.reference?.cost !== null &&
                                group.reference?.cost !== undefined && (
                                  <small>
                                    Custo oficial neste patch: {group.reference.cost} de ouro
                                  </small>
                                )}
                              {!!group.reference?.unlock_conditions.length && (
                                <details>
                                  <summary>Requisitos de desbloqueio</summary>
                                  <ul>
                                    {group.reference.unlock_conditions.map((condition, index) => (
                                      <li key={index}>{condition}</li>
                                    ))}
                                  </ul>
                                  {group.reference.required_player_level !== null &&
                                    group.reference.required_player_level > 0 && (
                                      <p>Nível mínimo: {group.reference.required_player_level}</p>
                                    )}
                                  {group.reference.requires_post_combat_unlock && (
                                    <p>Desbloqueio após o combate.</p>
                                  )}
                                  {group.reference.field_in_combat && (
                                    <p>A condição exige a unidade em combate.</p>
                                  )}
                                </details>
                              )}
                              <small>
                                {displayPatch(group.patch)
                                  ? `Patch ${displayPatch(group.patch)}`
                                  : "Versão não confirmada"}
                              </small>
                            </div>
                          </td>
                          <td>
                            {group.metrics.match_count}
                            {group.small_sample && <small>Amostra pequena</small>}
                          </td>
                          <td>{number(group.metrics.average_placement)}</td>
                          <td>{number(group.metrics.top_four_rate, "%")}</td>
                          <td>{number(group.metrics.win_rate, "%")}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            ) : (
              <p>
                Nenhum quadro disponível nesta amostra. Novos lobbies entram ao atualizar um perfil
                real; a demonstração preserva apenas seus dados fictícios.
              </p>
            )}
            {current.omitted_groups > 0 && (
              <p className="chart-caption">
                Mais {current.omitted_groups} grupos com menor frequência não exibidos.
              </p>
            )}
          </>
        )}
        {population === "profile" && ranks.length > 0 && (
          <details className="rank-observations">
            <summary>Histórico de ranking consultado</summary>
            <ul>
              {ranks.map((rank) => (
                <li key={rank.observed_at}>
                  {rank.label} · {date(rank.observed_at)}
                </li>
              ))}
            </ul>
            <p className="chart-caption">
              Observado ao atualizar o perfil; não é o elo histórico de cada partida.
            </p>
          </details>
        )}
      </div>
    </section>
  );
}
