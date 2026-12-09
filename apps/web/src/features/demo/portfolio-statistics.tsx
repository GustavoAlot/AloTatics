"use client";
import { useState, type FormEvent } from "react";
import { publicMetaReportSchema } from "@/features/demo/portfolio-contracts";
import { usePortfolioResource } from "@/features/demo/use-portfolio-resource";
import { usePlayer } from "@/features/players/player-provider";
import { ReferenceNotice } from "@/features/meta/reference-notice";
import { displayAnalysisText } from "@/shared/presentation";
import { number } from "@/shared/format";

export function PortfolioStatistics() {
  const { configuration } = usePlayer();
  const [view, setView] = useState("champions");
  const [sort, setSort] = useState("frequency");
  const [draft, setDraft] = useState("");
  const [champion, setChampion] = useState("");
  const query = new URLSearchParams({ view, sort });
  if (champion) query.set("character_id", champion);
  const { data, loading, error } = usePortfolioResource(
    `/api/portfolio/meta?${query}`,
    publicMetaReportSchema,
  );
  function search(event: FormEvent) {
    event.preventDefault();
    setChampion(draft.trim());
  }
  const canFilterChampion = ["champions", "items", "builds"].includes(view);
  return (
    <section className="panel portfolio-statistics">
      <div className="panel-heading">
        <h2>Estatísticas da amostra de alto elo</h2>
        <span className="tag">BASE SALVA</span>
      </div>
      <div className="portfolio-statistics-body">
        <p>
          Consulte os resultados observados nos lobbies coletados. Estes números pertencem à
          referência de alto elo e são separados das métricas pessoais do perfil acima.
        </p>
        <ReferenceNotice reference={configuration?.portfolio?.reference} />
        <form className="portfolio-statistics-controls" onSubmit={search}>
          <label>
            Consultar
            <select
              value={view}
              onChange={(event) => {
                setView(event.target.value);
                setChampion("");
                setDraft("");
              }}
            >
              <option value="champions">Campeões</option>
              <option value="compositions">Núcleos de composição</option>
              <option value="items">Itens por campeão</option>
              <option value="builds">Combinações de itens</option>
              <option value="traits">Sinergias</option>
            </select>
          </label>
          <label>
            Ordenar por
            <select value={sort} onChange={(event) => setSort(event.target.value)}>
              <option value="frequency">Mais observados</option>
              <option value="average_placement">Menor colocação média</option>
              <option value="top_four_rate">Maior taxa de Top 4</option>
            </select>
          </label>
          {canFilterChampion && (
            <label>
              Campeão
              <input
                maxLength={100}
                placeholder="Ex.: Ahri"
                value={draft}
                onChange={(event) => setDraft(event.target.value)}
              />
            </label>
          )}
          {canFilterChampion && (
            <button className="button button-secondary" type="submit">
              Filtrar
            </button>
          )}
        </form>
        <p className="help-text">
          Até oito grupos, com pelo menos 20 observações cada. Uma unidade ou build pode aparecer em
          vários quadros do mesmo lobby.
        </p>
        {loading && <p role="status">Consultando estatísticas salvas…</p>}
        {error && <p role="alert">{error}</p>}
        {data && data.groups.length === 0 && (
          <p>Nenhum grupo desta amostra atende aos filtros. Tente outro campeão ou consulta.</p>
        )}
        {data && data.groups.length > 0 && (
          <div
            className="table-scroll"
            role="region"
            aria-label="Estatísticas da referência de alto elo"
            tabIndex={0}
          >
            <table className="portfolio-meta-table">
              <caption className="sr-only">Resultados de quadros finais na amostra salva</caption>
              <thead>
                <tr>
                  <th scope="col">Grupo observado</th>
                  <th scope="col">Quadros</th>
                  <th scope="col">Média</th>
                  <th scope="col">Top 4</th>
                  <th scope="col">Vitórias</th>
                </tr>
              </thead>
              <tbody>
                {data.groups.map((group, index) => (
                  <tr key={`${group.label}-${index}`}>
                    <td>
                      <strong>{displayAnalysisText(group.label)}</strong>
                      {group.item_labels.length > 0 && (
                        <small>{group.item_labels.join(" · ")}</small>
                      )}
                    </td>
                    <td>{number(group.outcome.board_count)}</td>
                    <td>{number(group.outcome.average_placement)}</td>
                    <td>{number(group.outcome.top_four_rate, "%")}</td>
                    <td>{number(group.outcome.win_rate, "%")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <p className="help-text">
          Associações entre tabuleiros finais não comprovam a causa do resultado. A amostra não
          cobre todos os jogadores nem todos os patches.
        </p>
      </div>
    </section>
  );
}
