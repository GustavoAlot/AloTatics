"use client";
import Link from "next/link";
import { ChartNoAxesCombined, Flag, History, Medal, Trophy } from "lucide-react";
import { usePlayer } from "./player-provider";
import { displayGameName } from "@/lib/presentation";
import { SiteFooter } from "./site-footer";
import type { Dashboard, Match } from "@/lib/contracts";

const decimal = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 2 });
export function number(value: number | null, suffix = "") {
  return value === null ? "—" : `${decimal.format(value)}${suffix}`;
}
export function displayId(value: string) {
  return displayGameName(value);
}
export function date(value: string) {
  return new Intl.DateTimeFormat("pt-BR", {
    dateStyle: "short",
    timeStyle: "short",
    timeZone: "America/Sao_Paulo",
  }).format(new Date(value));
}

export function FilterBar() {
  const { dashboard, filters, busy, profileLocked, changeFilters } = usePlayer();
  return (
    <div className="data-filters">
      <label>
        Partidas
        <select
          value={filters.limit}
          disabled={busy || profileLocked}
          onChange={(event) =>
            changeFilters({ ...filters, limit: Number(event.target.value) as 10 | 20 | 50 })
          }
        >
          {([10, 20, 50] as const).map((count) => (
            <option value={count} key={count}>
              {count} partidas
            </option>
          ))}
        </select>
      </label>
      <label>
        Fila
        <select
          disabled={busy || profileLocked}
          value={filters.queue}
          onChange={(e) =>
            changeFilters({
              ...filters,
              queue: Number(e.target.value) as 1090 | 1100,
              patch: "",
              set: "",
            })
          }
        >
          <option value={1100}>TFT ranqueada</option>
          <option value={1090}>TFT normal</option>
        </select>
      </label>
      <label>
        Set
        <select
          disabled={busy || profileLocked}
          value={filters.set}
          onChange={(e) => changeFilters({ ...filters, set: e.target.value, patch: "" })}
        >
          <option value="">Mais recente no histórico</option>
          {dashboard?.available_sets.map((set) => (
            <option value={set} key={set}>
              Set {set}
            </option>
          ))}
        </select>
      </label>
      <label>
        Patch
        <select
          disabled={busy || profileLocked}
          value={filters.patch}
          onChange={(e) => changeFilters({ ...filters, patch: e.target.value })}
        >
          <option value="">Todos os patches deste set</option>
          {dashboard?.available_patches.map((patch) => (
            <option value={patch} key={patch}>
              {patch}
            </option>
          ))}
        </select>
      </label>
      <p>
        {dashboard
          ? `${dashboard.metrics.match_count} exibidas · ${dashboard.stored_matches} salvas`
          : busy
            ? "Carregando dados…"
            : "Sem histórico carregado"}
      </p>
    </div>
  );
}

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

export function MatchTable({ matches, playerId }: { matches: Match[]; playerId: string }) {
  return (
    <div className="table-scroll">
      <table className="match-table">
        <caption className="sr-only">Partidas recentes; datas no horário de Brasília</caption>
        <thead>
          <tr>
            <th>Colocação</th>
            <th>Partida</th>
            <th>Tabuleiro final</th>
            <th>Sinergia principal</th>
            <th>Nível</th>
            <th>Detalhes</th>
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
                    Set {match.set_number} · {match.patch}
                  </small>
                </td>
                <td>
                  <div className="unit-line">
                    {match.units.slice(0, 5).map((unit, i) => (
                      <span
                        key={`${unit.character_id}-${i}`}
                        title={`${displayId(unit.character_id)} · ${unit.tier} estrelas`}
                      >
                        {displayId(unit.character_id)}
                      </span>
                    ))}
                    {match.units.length > 5 && <small>+{match.units.length - 5}</small>}
                  </div>
                </td>
                <td>{dominant ? displayId(dominant.name) : "Não informada"}</td>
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
        <span className="phase-label">Janelas consecutivas</span>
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
          Amostras podem ter tamanhos e patches diferentes.
        </p>
      </div>
    </section>
  );
}

function GroupTables({ data }: { data: Dashboard }) {
  return (
    <div className="chart-grid">
      <section className="panel">
        <div className="panel-heading">
          <h2>Desempenho por sinergia principal</h2>
        </div>
        <div className="table-scroll">
          <table className="group-table">
            <thead>
              <tr>
                <th>Sinergia / patch</th>
                <th>Jogos</th>
                <th>Média</th>
                <th>Top 4</th>
              </tr>
            </thead>
            <tbody>
              {data.compositions.map((group) => (
                <tr key={group.key}>
                  <td>
                    {displayId(group.label)}
                    <small>
                      Set {group.key.split(":")[0]} · {group.key.split(":")[1]}
                    </small>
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
          Sinergia ativa com mais unidades. Resultados separados por set, patch e fila.
        </p>
      </section>
      <section className="panel">
        <div className="panel-heading">
          <h2>Desempenho por patch</h2>
          <span className="phase-label">Amostra selecionada</span>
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
                  <td>{group.label}</td>
                  <td>{group.match_count}</td>
                  <td>{number(group.average_placement)}</td>
                  <td>{number(group.win_rate, "%")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

function Frequencies({ data }: { data: Dashboard }) {
  return (
    <div className="frequency-grid">
      {[
        { title: "Sinergias frequentes", values: data.traits },
        { title: "Unidades recorrentes", values: data.units },
        { title: "Itens recorrentes", values: data.items },
      ].map(({ title, values }) => (
        <section className="panel" key={title}>
          <div className="panel-heading">
            <h2>{title}</h2>
          </div>
          <ul className="frequency-list">
            {values.slice(0, 6).map((item) => (
              <li key={item.name}>
                <span>{displayId(item.name)}</span>
                <strong>
                  {item.count}
                  <small> partidas</small>
                </strong>
              </li>
            ))}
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
  const { dashboard, busy, filters } = usePlayer();
  return (
    <main className="workspace-content" id="main-content">
      <div className="page-heading">
        <div>
          <span className="eyebrow">
            {historyOnly ? "ALOTACTICS MATCH HISTORY" : "ALOTACTICS OVERVIEW"}
          </span>
          <h1>{historyOnly ? "Cada partida, em detalhes." : "Seu jogo, em perspectiva."}</h1>
          <p>
            {historyOnly
              ? "Confira os resultados e o tabuleiro de cada partida."
              : "Acompanhe seus resultados e descubra seus melhores desempenhos."}
          </p>
        </div>
      </div>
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
              <GroupTables data={dashboard} />
              <Frequencies data={dashboard} />
            </>
          )}
          <section className="panel history-panel">
            <div className="panel-heading">
              <h2>
                <History size={18} /> Histórico de partidas
              </h2>
              <span className="phase-label">
                {dashboard.matches.length} de até {filters.limit} selecionadas
              </span>
            </div>
            <MatchTable matches={dashboard.matches} playerId={dashboard.player.id} />
          </section>
          <p className="history-note">
            Atualizado em {date(dashboard.synced_at)} · {dashboard.excluded_matches} partidas fora
            dos filtros.
          </p>
        </>
      )}
      <SiteFooter />
    </main>
  );
}
