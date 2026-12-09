"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { fetchDashboard } from "@/features/analytics/api";
import { fetchMatch } from "@/features/players/api";
import type { Match, Player } from "@/features/players/contracts";
import { date, number } from "@/shared/format";
import { SiteFooter } from "@/shared/components/site-footer";
import { GameAsset } from "@/features/game-assets/game-asset";
import { displayPatch } from "@/shared/presentation";
export function MatchDetail({ playerId, matchId }: { playerId: string; matchId: string }) {
  const [data, setData] = useState<{ match: Match; player: Player } | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    Promise.all([
      fetchMatch(playerId, matchId, controller.signal),
      fetchDashboard(playerId, { limit: 10, patch: "", set: "", queue: 1100 }, controller.signal),
    ])
      .then(([match, summary]) => {
        if (active) setData({ match, player: summary.player });
      })
      .catch((caught) => {
        if (active)
          setError(
            caught instanceof Error ? caught.message : "Não foi possível carregar esta partida.",
          );
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, [playerId, matchId]);
  return (
    <main className="workspace-content match-detail" id="main-content">
      <Link className="text-link" href="/history">
        Voltar ao histórico
      </Link>
      <div className="page-heading match-detail-heading">
        <div>
          <h1>Detalhes da partida</h1>
          <p>{data ? date(data.match.played_at) : "Detalhes da partida"}</p>
        </div>
      </div>
      {error && (
        <div className="data-error" role="alert">
          {error}
        </div>
      )}
      {!data && !error && (
        <div className="skeleton skeleton-panel" aria-label="Carregando partida" />
      )}
      {data && (
        <div className="match-detail-content">
          <div className="match-context">
            <strong>
              {data.player.game_name}#{data.player.tag_line}
            </strong>
            <span>Set {data.match.set_number}</span>
            {displayPatch(data.match.patch) && <span>Patch {displayPatch(data.match.patch)}</span>}
            {data.player.source === "demo" && <span className="demo-pill">Partida simulada</span>}
          </div>
          <div className="metrics-grid">
            {[
              { label: "Colocação", value: `${data.match.placement}º` },
              { label: "Nível final", value: String(data.match.level) },
              {
                label: "Duração da partida",
                value: `${number(data.match.duration_seconds / 60)} min`,
              },
              {
                label: "Tempo de sobrevivência",
                value:
                  data.match.survival_seconds === null
                    ? "Indisponível"
                    : `${number(data.match.survival_seconds / 60)} min`,
              },
            ].map((item) => (
              <article className="metric-card populated" key={item.label}>
                <div>{item.label}</div>
                <strong>{item.value}</strong>
              </article>
            ))}
          </div>
          {data.match.final_stats && (
            <section className="panel final-stats">
              <div className="panel-heading">
                <h2>Registros ao fim da partida</h2>
              </div>
              <div className="final-stats-body">
                <dl>
                  {[
                    { label: "Ouro restante", value: data.match.final_stats.gold_left },
                    { label: "Última rodada (índice)", value: data.match.final_stats.last_round },
                    {
                      label: "Jogadores eliminados",
                      value: data.match.final_stats.players_eliminated,
                    },
                    {
                      label: "Dano causado aos jogadores",
                      value: data.match.final_stats.damage_to_players,
                    },
                  ].map(({ label, value }) => (
                    <div key={label}>
                      <dt>{label}</dt>
                      <dd>{value === null ? "Não informado" : number(value)}</dd>
                    </div>
                  ))}
                </dl>
                <p className="chart-caption">
                  Valores finais; não mostram gastos por rodada, rerolls ou dano dos campeões.
                </p>
              </div>
            </section>
          )}
          <section className="panel">
            <div className="panel-heading">
              <h2>Unidades e itens observados</h2>
              <span className="phase-label">
                {data.match.queue_id === 1100
                  ? "Ranqueada"
                  : data.match.queue_id === 1090
                    ? "Normal"
                    : "Outro modo"}
              </span>
            </div>
            <div className="unit-grid">
              {data.match.units.map((unit, index) => (
                <article className="unit-card" key={`${unit.character_id}-${index}`}>
                  <h3>
                    <GameAsset
                      kind="champion"
                      id={unit.character_id}
                      size={64}
                      scope={{
                        set_number: data.match.set_number,
                        patch: data.match.patch,
                        demo: data.player.source === "demo",
                      }}
                    />
                  </h3>
                  <p className="unit-stars">{unit.tier} estrelas</p>
                  <ul className="unit-equipment">
                    {(unit.item_names.length
                      ? unit.item_names
                      : unit.item_ids.map(() => "Item sem nome disponível")
                    ).map((item, i) => (
                      <li key={`${item}-${i}`}>
                        <GameAsset
                          kind="item"
                          id={item}
                          size={24}
                          scope={{
                            set_number: data.match.set_number,
                            patch: data.match.patch,
                          }}
                        />
                      </li>
                    ))}
                  </ul>
                  {unit.item_names.length === 0 && unit.item_ids.length === 0 && (
                    <small>Itens não informados</small>
                  )}
                </article>
              ))}
            </div>
          </section>
          <section className="panel detail-traits">
            <div className="panel-heading">
              <h2>Sinergias</h2>
            </div>
            <ul className="frequency-list">
              {data.match.traits.map((trait) => (
                <li key={trait.name}>
                  <div className="trait-description">
                    <GameAsset
                      kind="trait"
                      id={trait.name}
                      scope={{
                        set_number: data.match.set_number,
                        patch: data.match.patch,
                        demo: data.player.source === "demo",
                      }}
                    />
                    <small>{trait.num_units} unidades</small>
                  </div>
                  <strong className="trait-status">
                    {trait.tier_current > 0 ? `Ativa · nível ${trait.tier_current}` : "Inativa"}
                  </strong>
                </li>
              ))}
            </ul>
          </section>
        </div>
      )}
      <SiteFooter />
    </main>
  );
}
