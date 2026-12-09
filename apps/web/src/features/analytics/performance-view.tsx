"use client";
import { number, date, displayId } from "@/shared/format";
import { FilterBar } from "@/features/analytics/filter-bar";
import Link from "next/link";
import { ChartNoAxesCombined, Flag, History, Medal, Trophy } from "lucide-react";
import { usePlayer } from "@/features/players/player-provider";
import { SiteFooter } from "@/shared/components/site-footer";
import type { Dashboard } from "@/features/analytics/contracts";
import type { Match } from "@/features/players/contracts";
import { GameAsset } from "@/features/game-assets/game-asset";
import { displayPatch } from "@/shared/presentation";
import { PatternsView } from "@/features/analytics/patterns-view";
import { PortfolioNotice } from "@/features/demo/portfolio-notice";
import { PortfolioStatistics } from "@/features/demo/portfolio-statistics";
function Metrics({ data }: { data: Dashboard }) {
  const cards = [
    {
      label: "Colocação média",
      icon: Medal,
      value: number(data.metrics.average_placement),
      help: "Menor é melhor",
    },
    {
      label: "Taxa de Top 4",
      icon: Flag,
      value: number(data.metrics.top_four_rate, "%"),
      help: "Colocações de 1º a 4º",
    },
    {
      label: "Taxa de vitórias",
      icon: Trophy,
      value: number(data.metrics.win_rate, "%"),
      help: "Partidas em 1º lugar",
    },
    {
      label: "Partidas na amostra",
      icon: History,
      value: number(data.metrics.match_count),
      help: "Após aplicar os filtros",
    },
  ];
  return (
    <div className="metrics-grid">
      {cards.map(({ label, icon: Icon, value, help }) => (
        <article className="metric-card populated" key={label}>
          <div>
            <span>{label}</span>
            <Icon size={18} />
          </div>
          <strong>{value}</strong>
          <small>{help}</small>
        </article>
      ))}
    </div>
  );
}
export function MatchTable({
  matches,
  playerId,
  demo = false,
}: {
  matches: Match[];
  playerId: string;
  demo?: boolean;
}) {
  return (
    <div
      className="table-scroll"
      role="region"
      aria-label="Tabela do histórico de partidas"
      tabIndex={0}
    >
      <table className="match-table">
        <caption className="sr-only">Partidas recentes; datas no horário de Brasília</caption>
        <thead>
          <tr>
            <th scope="col">Colocação</th>
            <th scope="col">Partida</th>
            <th scope="col">Tabuleiro final</th>
            <th scope="col">Sinergia principal</th>
            <th scope="col">Nível</th>
            <th scope="col">Detalhes</th>
          </tr>
        </thead>
        <tbody>
          {matches.map((match) => {
            const dominant = [...match.traits]
              .filter((t) => t.tier_current > 0)
              .sort(
                (a, b) =>
                  b.num_units - a.num_units ||
                  b.tier_current - a.tier_current ||
                  a.name.localeCompare(b.name),
              )[0];
            return (
              <tr key={match.id}>
                <td>
                  <span
                    className={`placement ${match.placement <= 4 ? "top-four" : "bottom-four"}`}
                  >
                    {match.placement}º
                  </span>
                </td>
                <td>
                  <strong>{date(match.played_at)}</strong>
                  <small>
                    Set {match.set_number}
                    {displayPatch(match.patch) ? ` · Patch ${displayPatch(match.patch)}` : ""}
                  </small>
                </td>
                <td>
                  <div className="champion-lineup">
                    {match.units.map((unit, i) => (
                      <GameAsset
                        key={`${unit.character_id}-${i}`}
                        kind="champion"
                        id={unit.character_id}
                        scope={{ set_number: match.set_number, patch: match.patch, demo }}
                        compact
                        size={40}
                        stars={unit.tier}
                      />
                    ))}
                  </div>
                </td>
                <td>
                  {dominant ? (
                    <>
                      <GameAsset
                        kind="trait"
                        id={dominant.name}
                        scope={{ set_number: match.set_number, patch: match.patch, demo }}
                      />
                      <small>{dominant.num_units} unidades</small>
                    </>
                  ) : (
                    "Não informada"
                  )}
                </td>
                <td>{match.level}</td>
                <td>
                  <Link
                    className="table-link"
                    href={`/matches/${encodeURIComponent(playerId)}/${encodeURIComponent(match.id)}`}
                  >
                    Ver partida
                  </Link>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      {matches.length === 0 && (
        <div className="empty-state">
          <h3>Nenhuma partida com estes filtros.</h3>
          <p>
            Confira a fila, o set e o patch. A lista recente da Riot pode incluir modos que não
            entram nestas métricas.
          </p>
        </div>
      )}
    </div>
  );
}
function Charts({ data }: { data: Dashboard }) {
  const evolution = [...data.matches].reverse();
  const max = Math.max(...data.distribution, 1);
  return (
    <div className="chart-grid">
      <section className="panel">
        <div className="panel-heading">
          <h2>
            <ChartNoAxesCombined size={18} /> Colocações recentes
          </h2>
          <span className="phase-label">Antigas → recentes</span>
        </div>
        <div
          className="placement-chart"
          role="img"
          aria-label={`Evolução: ${evolution.map((m) => `${m.placement}º`).join(", ")}`}
        >
          <div className="chart-y-axis">
            <span>1º</span>
            <span>4º</span>
            <span>8º</span>
          </div>
          <div className="placement-bars">
            {evolution.map((m) => (
              <div
                key={m.id}
                className="placement-column"
                title={`${date(m.played_at)} · ${m.placement}º lugar`}
              >
                <div
                  className={m.placement <= 4 ? "result-bar good" : "result-bar"}
                  style={{ height: `${((9 - m.placement) / 8) * 100}%` }}
                />
                <span>{m.placement}</span>
              </div>
            ))}
          </div>
        </div>
        <p className="chart-caption">Barras mais altas representam melhores colocações.</p>
      </section>
      <section className="panel">
        <div className="panel-heading">
          <h2>Distribuição de colocações</h2>
          <span className="phase-label">{data.metrics.match_count} partidas</span>
        </div>
        <div className="distribution-chart">
          {data.distribution.map((count, i) => (
            <div className="distribution-row" key={i}>
              <span>{i + 1}º</span>
              <div>
                <i className={i < 4 ? "good" : ""} style={{ width: `${(count / max) * 100}%` }} />
              </div>
              <strong>{count}</strong>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
function Comparison({ data }: { data: Dashboard }) {
  const c = data.comparison;
  return (
    <section className="panel">
      <div className="panel-heading">
        <h2>Comparação entre períodos</h2>
      </div>
      <div className="period-comparison">
        <div>
          <span>Mais recentes · {c.recent.match_count} partidas</span>
          <strong>{number(c.recent.average_placement)}</strong>
          <small>colocação média · Top 4: {number(c.recent.top_four_rate, "%")}</small>
        </div>
        <div>
          <span>Anteriores · {c.previous.match_count} partidas</span>
          <strong>{number(c.previous.average_placement)}</strong>
          <small>colocação média · Top 4: {number(c.previous.top_four_rate, "%")}</small>
        </div>
        <p>
          {c.average_placement_delta === null
            ? "Histórico insuficiente para uma janela anterior."
            : `Variação da média: ${number(c.average_placement_delta)}. Um valor negativo indica uma colocação média menor.`}{" "}
          As amostras e versões podem diferir.
        </p>
      </div>
    </section>
  );
}
function GroupTables({ data }: { data: Dashboard }) {
  const hasKnownPatches = data.patches.some((group) => displayPatch(group.label));
  return (
    <div className={`chart-grid${hasKnownPatches ? "" : " single-panel"}`}>
      <section className="panel">
        <div className="panel-heading">
          <h2>Suas sinergias principais</h2>
        </div>
        <div className="table-scroll">
          <table className="group-table">
            <thead>
              <tr>
                <th>Sinergia</th>
                <th>Jogos</th>
                <th>Média</th>
                <th>Top 4</th>
              </tr>
            </thead>
            <tbody>
              {data.compositions.map((group) => (
                <tr key={group.key}>
                  <td>
                    <GameAsset
                      kind="trait"
                      id={group.label}
                      scope={{
                        set_number: Number(group.key.split(":")[0]),
                        patch: group.key.split(":")[1],
                        demo: data.player.source === "demo",
                      }}
                    />
                    {displayPatch(group.key.split(":")[1]) && (
                      <small>Patch {displayPatch(group.key.split(":")[1])}</small>
                    )}
                  </td>
                  <td>{group.match_count}</td>
                  <td>{number(group.average_placement)}</td>
                  <td>{number(group.top_four_rate, "%")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="chart-caption">
          Agrupadas pela sinergia ativa com mais unidades no tabuleiro final.
        </p>
      </section>
      {hasKnownPatches && (
        <section className="panel">
          <div className="panel-heading">
            <h2>Desempenho por patch</h2>
          </div>
          <div className="table-scroll">
            <table className="group-table">
              <thead>
                <tr>
                  <th>Patch</th>
                  <th>Jogos</th>
                  <th>Média</th>
                  <th>Vitórias</th>
                </tr>
              </thead>
              <tbody>
                {data.patches.map((group) => (
                  <tr key={group.key}>
                    <td>{displayPatch(group.label) || "Não informado"}</td>
                    <td>{group.match_count}</td>
                    <td>{number(group.average_placement)}</td>
                    <td>{number(group.win_rate, "%")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
function Frequencies({ data }: { data: Dashboard }) {
  return (
    <div className="frequency-grid">
      {[
        { title: "Sinergias frequentes", values: data.traits, kind: "trait" as const },
        { title: "Unidades recorrentes", values: data.units, kind: "champion" as const },
        { title: "Itens recorrentes", values: data.items, kind: "item" as const },
      ].map(({ title, values, kind }) => (
        <section className="panel" key={title}>
          <div className="panel-heading">
            <h2>{title}</h2>
          </div>
          <ul className="frequency-list">
            {values.slice(0, 6).map((item) => {
              const observed =
                data.matches.find((match) =>
                  kind === "trait"
                    ? match.traits.some((trait) => trait.name === item.name)
                    : kind === "champion"
                      ? match.units.some((unit) => unit.character_id === item.name)
                      : match.units.some((unit) => unit.item_names.includes(item.name)),
                ) || data.matches[0];
              return (
                <li key={item.name}>
                  <span>
                    {observed ? (
                      <GameAsset
                        kind={kind}
                        id={item.name}
                        scope={{
                          set_number: observed.set_number,
                          patch: observed.patch,
                          demo: data.player.source === "demo",
                        }}
                      />
                    ) : (
                      displayId(item.name)
                    )}
                  </span>
                  <strong>
                    {item.count}
                    <small> partidas</small>
                  </strong>
                </li>
              );
            })}
          </ul>
          {values.length === 0 && (
            <p className="chart-caption">Nenhum dado informado nesta amostra.</p>
          )}
        </section>
      ))}
    </div>
  );
}
export function PerformanceView({ historyOnly = false }: { historyOnly?: boolean }) {
  const { dashboard, busy, configuration } = usePlayer();
  return (
    <main className="workspace-content" id="main-content">
      <div className="page-heading">
        <div>
          <h1>{historyOnly ? "Histórico de partidas" : "Visão geral"}</h1>
          <p>
            {historyOnly
              ? "Resultados, campeões e sinergias das suas partidas."
              : "Seu desempenho recente e os pontos para continuar evoluindo."}
          </p>
        </div>
      </div>
      <PortfolioNotice />
      <FilterBar />
      {busy && (
        <div className="data-loading" aria-busy="true" role="status">
          <div className="skeleton skeleton-title" />
          <div className="skeleton skeleton-panel" />
          <p>Carregando partidas e métricas…</p>
        </div>
      )}
      {dashboard && !busy && (
        <>
          {!historyOnly && (
            <>
              <Metrics data={dashboard} />
              <Charts data={dashboard} />
              <Comparison data={dashboard} />
              {configuration?.portfolio && <PortfolioStatistics />}
              <PatternsView />
              <GroupTables data={dashboard} />
              <Frequencies data={dashboard} />
            </>
          )}
          <section className="panel history-panel">
            <div className="panel-heading">
              <h2>
                <History size={18} /> Histórico de partidas
              </h2>
              <span className="phase-label">{dashboard.matches.length} partidas</span>
            </div>
            <MatchTable
              matches={dashboard.matches}
              playerId={dashboard.player.id}
              demo={dashboard.player.source === "demo"}
            />
          </section>
          <p className="history-note">Atualizado em {date(dashboard.synced_at)}</p>
        </>
      )}
      <SiteFooter />
    </main>
  );
}
