"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { fetchDashboard } from "@/features/analytics/api";
import { fetchMatch } from "@/features/players/api";
import type { Match, Player } from "@/features/players/contracts";
import { date, number } from "@/shared/format";
import { SiteFooter } from "@/shared/components/site-footer";
import { GameAsset } from "@/features/game-assets/game-asset";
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
    <main className="workspace-content" id="main-content">
      <Link className="text-link" href="/history">
        Voltar ao histórico
      </Link>
      <div className="page-heading match-detail-heading">
        <div>
          <span className="eyebrow">PARTIDA CONCLUÍDA</span>
          <h1>O tabuleiro final.</h1>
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
        <>
          <div className={`notice ${data.player.source === "demo" ? "simulated" : "connected"}`}>
            <p>
              <strong>
                {data.player.source === "demo"
                  ? "Partida simulada · cenário histórico fictício"
                  : "Histórico Riot"}
              </strong>
              <br />
              {data.player.game_name}#{data.player.tag_line} · {date(data.match.played_at)} · Set{" "}
              {data.match.set_number} · Patch {data.match.patch}
            </p>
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
                  <p>{unit.tier} estrelas</p>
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
                  <span>
                    <GameAsset
                      kind="trait"
                      id={trait.name}
                      scope={{
                        set_number: data.match.set_number,
                        patch: data.match.patch,
                        demo: data.player.source === "demo",
                      }}
                    />{" "}
                    · {trait.num_units} unidades
                  </span>
                  <strong>
                    {trait.tier_current > 0 ? `Ativa · nível ${trait.tier_current}` : "Inativa"}
                  </strong>
                </li>
              ))}
            </ul>
          </section>
        </>
      )}
      <SiteFooter />
    </main>
  );
}
