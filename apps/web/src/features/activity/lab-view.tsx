"use client";
import { useEffect, useState } from "react";
import { FlaskConical, RefreshCw } from "lucide-react";
import { fetchLab } from "@/features/activity/api";
import type { ApiError } from "@/shared/http";
import type { LabState } from "@/features/activity/contracts";
import { usePlayer } from "@/features/players/player-provider";
import { date, number } from "@/shared/format";
import { SiteFooter } from "@/shared/components/site-footer";

export function LabView() {
  const { configuration } = usePlayer();
  const [state, setState] = useState<LabState | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [offset, setOffset] = useState(0),
    [kind, setKind] = useState(""),
    [status, setStatus] = useState("");
  const [revision, setRevision] = useState(0);
  const [loading, setLoading] = useState(true);
  const local = configuration?.mode === "local";
  useEffect(() => {
    if (!local) return;
    const controller = new AbortController();
    fetchLab(offset, kind, status, controller.signal)
      .then((result) => {
        setState(result);
        setError(null);
      })
      .catch((caught) => {
        if (!controller.signal.aborted) setError(caught);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [local, offset, kind, status, revision]);
  return (
    <main className="workspace-content" id="main-content">
      <div className="page-heading">
        <div>
          <span className="eyebrow">ÁREA INTERNA DE DESENVOLVIMENTO</span>
          <h1>Veja o que a IA executou.</h1>
          <p>
            Chamadas reais, limites e resultados dos testes. Consultar esta tela não chama o Gemini.
          </p>
        </div>
        <FlaskConical size={28} />
      </div>
      {!local ? (
        <div className="notice">
          <p>O AI Lab está disponível apenas no ambiente local de desenvolvimento.</p>
        </div>
      ) : (
        <>
          <div className="lab-toolbar">
            <button
              className="button button-secondary"
              onClick={() => {
                setLoading(true);
                setRevision((v) => v + 1);
              }}
            >
              <RefreshCw size={16} />
              Atualizar dados
            </button>
            <span className="help-text">Janela móvel das últimas 24 horas</span>
          </div>
          {loading && <p role="status">Consultando registros…</p>}
          {error && (
            <div className="data-error" role="alert">
              {error.message}
            </div>
          )}
          {state && (
            <>
              <div className="lab-budgets">
                {[
                  ["Geração — global", state.generation_budget],
                  ["Geração — sua sessão", state.session_budget],
                  ["Embeddings — global", state.embedding_budget],
                ].map(([label, raw]) => {
                  const budget = raw as LabState["generation_budget"];
                  return (
                    <section className="panel lab-budget" key={String(label)}>
                      <h2>{String(label)}</h2>
                      <strong>
                        {budget.remaining}
                        <small> chamadas disponíveis de {budget.limit}</small>
                      </strong>
                      <p>{budget.reserved} tentativas reservadas; falhas também contam.</p>
                      {budget.next_available_at && (
                        <p>
                          Próxima liberação ou fim do intervalo: {date(budget.next_available_at)}
                        </p>
                      )}
                    </section>
                  );
                })}
              </div>
              <p className="help-text">
                A sessão é um identificador anônimo deste navegador, não um login. Os limites
                globais continuam valendo ao trocar de sessão. Cotas do Google são independentes
                destes contadores.
              </p>
              <section className="panel lab-executions">
                <div className="panel-heading">
                  <h2>Histórico de chamadas</h2>
                  <span>{state.total_executions} registros no filtro</span>
                </div>
                <div className="lab-toolbar">
                  <label>
                    Tipo
                    <select
                      value={kind}
                      onChange={(e) => {
                        setKind(e.target.value);
                        setOffset(0);
                      }}
                    >
                      <option value="">Todos</option>
                      <option value="generation">Geração</option>
                      <option value="embedding">Embedding</option>
                    </select>
                  </label>
                  <label>
                    Estado
                    <select
                      value={status}
                      onChange={(e) => {
                        setStatus(e.target.value);
                        setOffset(0);
                      }}
                    >
                      <option value="">Todos</option>
                      <option value="success">Concluída</option>
                      <option value="failed">Falhou</option>
                      <option value="running">Em andamento</option>
                    </select>
                  </label>
                </div>
                <div className="table-scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>Quando / finalidade</th>
                        <th>Modelo</th>
                        <th>Estado</th>
                        <th>Latência</th>
                        <th>Tokens entrada / saída / total</th>
                      </tr>
                    </thead>
                    <tbody>
                      {state.executions.map((entry) => (
                        <tr key={entry.id}>
                          <td>
                            {date(entry.created_at)}
                            <small>
                              {entry.purpose}
                              {entry.prompt_version ? ` · v${entry.prompt_version}` : ""}
                            </small>
                          </td>
                          <td>
                            {entry.actual_model || entry.model}
                            <small>
                              {entry.dimensions
                                ? `${entry.dimensions} dimensões`
                                : `${number(entry.context_chars)} caracteres de contexto`}
                            </small>
                          </td>
                          <td>
                            {entry.status === "success"
                              ? "Concluída"
                              : entry.status === "failed"
                                ? "Falhou"
                                : "Em andamento"}
                            {entry.error_code && <small>{entry.error_code}</small>}
                          </td>
                          <td>{number(entry.latency_ms)} ms</td>
                          <td>
                            {number(entry.usage.input_tokens)} / {number(entry.usage.output_tokens)}{" "}
                            / {number(entry.usage.total_tokens)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {!state.executions.length && (
                    <p className="chart-caption">Nenhuma chamada registrada neste filtro.</p>
                  )}
                </div>
                <div className="lab-toolbar">
                  <button
                    className="button button-secondary"
                    disabled={offset === 0}
                    onClick={() => setOffset((v) => Math.max(0, v - 25))}
                  >
                    Anteriores
                  </button>
                  <span>
                    {state.total_executions ? offset + 1 : 0}–
                    {Math.min(offset + 25, state.total_executions)} de {state.total_executions}
                  </span>
                  <button
                    className="button button-secondary"
                    disabled={offset + 25 >= state.total_executions}
                    onClick={() => setOffset((v) => v + 25)}
                  >
                    Próximos
                  </button>
                </div>
                <p className="chart-caption">
                  Tokens não informados aparecem como “—”. Ler relatórios em cache não cria chamadas
                  novas. Não estimamos cobrança nem mostramos raciocínio privado.
                </p>
              </section>
              <section className="panel">
                <div className="panel-heading">
                  <h2>Consultas recentes do Coach</h2>
                </div>
                <div className="finding-list">
                  {state.turns.length ? (
                    state.turns.map((turn) => (
                      <article key={turn.id}>
                        <h3>
                          {date(turn.created_at)} ·{" "}
                          {turn.status === "success"
                            ? "Concluída"
                            : turn.status === "failed"
                              ? "Falhou"
                              : "Em andamento"}
                        </h3>
                        <p>
                          {turn.model_calls} chamadas ao modelo · {turn.retrieved_chunks} trechos
                          recuperados · {turn.cited_sources} fontes citadas · {turn.failed_tools}{" "}
                          consultas com falha.
                        </p>
                        <code>{turn.tools.join(" · ") || "Sem ferramentas"}</code>
                        {turn.error_code && <p>{turn.error_code}</p>}
                      </article>
                    ))
                  ) : (
                    <p className="chart-caption">Nenhum envio registrado.</p>
                  )}
                </div>
              </section>
              <section className="panel">
                <div className="panel-heading">
                  <h2>Avaliações reproduzíveis</h2>
                  <span className="tag">SEM CHAMADAS EXTERNAS</span>
                </div>
                {state.evaluation ? (
                  <div className="finding-list">
                    <p>
                      Executadas em {date(state.evaluation.created_at)}. Estes resultados verificam
                      casos definidos, sem comprovar toda resposta do modelo.
                    </p>
                    {state.evaluation.suites.map((suite) => (
                      <article key={suite.name}>
                        <h3>
                          {suite.name}: {suite.passed}/{suite.total} casos passaram
                        </h3>
                        <p className="help-text">{suite.limitation}</p>
                        <details>
                          <summary>Ver casos</summary>
                          <ul>
                            {suite.cases.map((item) => (
                              <li key={item.id}>
                                {item.passed ? "Passou" : "Falhou"} · {item.id}
                              </li>
                            ))}
                          </ul>
                        </details>
                      </article>
                    ))}
                  </div>
                ) : (
                  <p className="chart-caption">Nenhuma avaliação foi salva ainda.</p>
                )}
                <p className="chart-caption">
                  Para executar e registrar localmente:{" "}
                  <code>python scripts/evaluate_all.py --save</code>. O botão de atualização apenas
                  lê resultados.
                </p>
              </section>
            </>
          )}
        </>
      )}
      <SiteFooter />
    </main>
  );
}
