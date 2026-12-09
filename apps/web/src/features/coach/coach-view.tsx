"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import Link from "next/link";
import { LoaderCircle, MessageSquare, Plus, Send, UserRound } from "lucide-react";
import { ApiError } from "@/shared/http";
import {
  createConversation,
  fetchConversation,
  fetchConversations,
  sendCoachMessage,
} from "@/features/coach/api";
import { displayAnalysisText, displayPatch } from "@/shared/presentation";
import type { CoachTurn, Conversation, ConversationDetail } from "@/features/coach/contracts";
import { usePlayer } from "@/features/players/player-provider";
import type { Player } from "@/features/players/contracts";
import { date, number } from "@/shared/format";
import { FilterBar } from "@/features/analytics/filter-bar";
import { SiteFooter } from "@/shared/components/site-footer";
import { RecordedCoachExample } from "@/features/demo/recorded-example";
import { ReferenceNotice } from "@/features/meta/reference-notice";
import { PortfolioCoach } from "@/features/demo/portfolio-coach";

const suggestions = [
  "Como está meu desempenho nesta amostra?",
  "Quais sinergias principais tiveram melhores resultados?",
  "Meu desempenho mudou em relação ao período anterior?",
  "O que dá para observar na minha última partida?",
];
function Turn({ turn }: { turn: CoachTurn }) {
  return (
    <article className="coach-turn">
      <div className="coach-question">
        <span>VOCÊ</span>
        <p>{turn.message}</p>
      </div>
      <div className="coach-answer">
        <span className="eyebrow">
          <MessageSquare size={15} /> ALOTACTICS COACH
        </span>
        {turn.answer ? (
          <>
            <p className="coach-answer-text">{displayAnalysisText(turn.answer.answer)}</p>
            <ReferenceNotice reference={turn.answer.meta_reference} />
            {turn.answer.match_window && (
              <div className="coach-exercise" aria-label="Recorte da análise">
                <strong>
                  {turn.answer.match_window.analyzed_count} de{" "}
                  {turn.answer.match_window.requested_count} partidas solicitadas
                </strong>
                <p>
                  Colocação média: {number(turn.answer.match_window.metrics.average_placement)} ·
                  Top 4: {number(turn.answer.match_window.metrics.top_four_rate, "%")} · Vitórias:{" "}
                  {number(turn.answer.match_window.metrics.win_rate, "%")}
                </p>
                {turn.answer.match_window.placements.length > 0 && (
                  <p>
                    Da mais recente à mais antiga:{" "}
                    {turn.answer.match_window.placements.map((p) => `${p}º`).join(" → ")}.
                  </p>
                )}
                {!turn.answer.match_window.complete && (
                  <p>
                    Recorte parcial: o histórico selecionado ou o limite de 10 partidas por pergunta
                    restringiu esta análise.
                  </p>
                )}
                <ul>
                  {(turn.answer.match_observations ?? []).map((observation) => (
                    <li key={observation.recent_index}>
                      <strong>Partida {observation.recent_index}</strong>
                      <p>{displayAnalysisText(observation.observation)}</p>
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {turn.answer.evidence_status !== "grounded" && (
              <p className="help-text">Conclusão limitada pelas informações disponíveis.</p>
            )}
            {turn.answer.suggested_exercise && (
              <div className="coach-exercise">
                <strong>Próximo passo</strong>
                <p>{displayAnalysisText(turn.answer.suggested_exercise)}</p>
              </div>
            )}
          </>
        ) : (
          <p role={turn.status === "failed" ? "alert" : "status"}>
            {turn.error_message ||
              "Envio em processamento. Recarregue a conversa para consultar o resultado."}
          </p>
        )}
      </div>
    </article>
  );
}

function CoachSession({ player }: { player: Player }) {
  const playerId = player.id;
  const { filters, configuration, setProfileLocked } = usePlayer();
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [detail, setDetail] = useState<ConversationDetail | null>(null);
  const [selectedId, setSelectedId] = useState("");
  const [draft, setDraft] = useState("");
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [revision, setRevision] = useState(0);
  const [pending, setPending] = useState<{ request_id: string; message: string } | null>(null);
  const [retryUntil, setRetryUntil] = useState(0);
  const [clock, setClock] = useState(Date.now);
  const retryAt = Math.max(
    retryUntil,
    ...(detail?.turns.map((turn) => (turn.retry_at ? Date.parse(turn.retry_at) : 0)) ?? []),
  );
  const waitSeconds = Math.max(0, Math.ceil((retryAt - clock) / 1000));
  useEffect(() => {
    if (!retryAt) return;
    const timer = window.setInterval(() => {
      const now = Date.now();
      setClock(now);
      if (now >= retryAt) window.clearInterval(timer);
    }, 250);
    return () => window.clearInterval(timer);
  }, [retryAt]);
  useEffect(() => {
    setProfileLocked(working);
    return () => setProfileLocked(false);
  }, [working, setProfileLocked]);
  const endRef = useRef<HTMLDivElement>(null);
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    fetchConversations(playerId, controller.signal)
      .then((items) => {
        if (!active) return;
        setConversations(items);
        setSelectedId(items[0]?.id || "");
        setLoading(false);
      })
      .catch((caught) => {
        if (active) {
          setError(caught);
          setLoading(false);
        }
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, [playerId]);
  useEffect(() => {
    if (!selectedId) return;
    const controller = new AbortController();
    let active = true;
    fetchConversation(playerId, selectedId, controller.signal)
      .then((result) => {
        if (active) {
          setDetail(result);
          setClock(Date.now());
          setError(null);
        }
      })
      .catch((caught) => {
        if (active) setError(caught);
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, [playerId, selectedId, revision]);
  useEffect(() => {
    endRef.current?.scrollIntoView({ block: "nearest" });
  }, [detail?.turns.length, working]);

  async function newConversation() {
    setWorking(true);
    setError(null);
    try {
      const created = await createConversation(playerId, filters);
      if (!mounted.current) return;
      setConversations((items) => [created, ...items]);
      setDetail({ conversation: created, turns: [] });
      setSelectedId(created.id);
      setPending(null);
      setDraft("");
    } catch (caught) {
      if (mounted.current) setError(caught as ApiError);
    } finally {
      if (mounted.current) setWorking(false);
    }
  }
  async function send(message: { request_id: string; message: string }) {
    if (!detail) return;
    setWorking(true);
    setError(null);
    setPending(message);
    try {
      const turn = await sendCoachMessage(playerId, detail.conversation.id, message);
      if (!mounted.current) return;
      setDetail(
        (previous) =>
          previous && {
            ...previous,
            turns: [...previous.turns.filter((t) => t.request_id !== turn.request_id), turn],
          },
      );
      setPending(null);
      setDraft(turn.status === "success" ? "" : message.message);
      setClock(Date.now());
    } catch (caught) {
      if (mounted.current) {
        const failure = caught as ApiError;
        setError(failure);
        if (failure.retryAfter) {
          const now = Date.now();
          setClock(now);
          setRetryUntil(now + failure.retryAfter * 1000);
        }
      }
    } finally {
      if (mounted.current) setWorking(false);
    }
  }
  function submit(event: FormEvent) {
    event.preventDefault();
    if (draft.trim() && canSend)
      void send({ request_id: crypto.randomUUID(), message: draft.trim() });
  }
  const canCompose =
    !!configuration?.ai.enabled &&
    !!detail &&
    !working &&
    !pending &&
    detail.turns.length < (configuration?.coach.max_turns ?? 30);
  const canSend = canCompose && waitSeconds === 0;
  const currentFilters = detail?.conversation.filters;
  return (
    <>
      <fieldset className="diagnosis-controls" disabled={working}>
        <FilterBar />
      </fieldset>
      <p className="coach-privacy">
        Suas mensagens e os dados consultados são enviados ao Google Gemini.{" "}
        <Link href="/privacy">Dados e privacidade</Link>
      </p>
      {configuration && !configuration.ai.enabled && (
        <div className="notice">
          <p>
            O treinador está indisponível no momento. Suas conversas salvas continuam disponíveis.
          </p>
        </div>
      )}
      {error && (
        <div className="data-error" role="alert">
          <p>{error.message}</p>
          {pending ? (
            <button
              className="text-button"
              disabled={working || waitSeconds > 0}
              onClick={() => void send(pending)}
            >
              Verificar envio
            </button>
          ) : (
            <button
              className="text-button"
              disabled={working}
              onClick={() => {
                setError(null);
                setRevision((r) => r + 1);
              }}
            >
              Recarregar conversa
            </button>
          )}
        </div>
      )}
      <div className="coach-layout">
        <aside className="panel coach-conversations" aria-label="Conversas salvas">
          <div className="panel-heading">
            <h2>Conversas</h2>
            <span className="phase-label" aria-label={`${conversations.length} conversas`}>
              {conversations.length}
            </span>
          </div>
          <button
            className="button button-secondary"
            disabled={working || loading || !!pending}
            onClick={() => void newConversation()}
          >
            <Plus size={16} /> Nova conversa
          </button>
          <p className="help-text">
            As conversas são separadas por jogador. Uma nova conversa usa os filtros selecionados.
          </p>
          {loading && <p role="status">Carregando conversas…</p>}
          <div className="coach-conversation-list">
            {conversations.map((conversation) => (
              <button
                key={conversation.id}
                aria-pressed={selectedId === conversation.id}
                disabled={working || !!pending}
                onClick={() => {
                  setDetail(null);
                  setSelectedId(conversation.id);
                  setError(null);
                }}
              >
                <MessageSquare size={16} />
                <span>
                  {conversation.title}
                  <small>
                    {date(conversation.created_at)} · Set{" "}
                    {conversation.filters.set_number ?? "sem dados"}
                  </small>
                </span>
              </button>
            ))}
          </div>
        </aside>
        <section className="panel coach-chat" aria-label="Chat do treinador" aria-busy={working}>
          <div className="panel-heading">
            <h2>
              <MessageSquare size={18} /> Revisão com seu treinador
            </h2>
            <span className="tag">{player.source === "riot" ? "HISTÓRICO RIOT" : "DEMO"}</span>
          </div>
          <div className="coach-player-context" role="group" aria-label="Jogador desta conversa">
            <UserRound size={20} aria-hidden="true" />
            <div>
              <span>Jogador desta conversa · {player.region}</span>
              <strong>
                {player.game_name}#{player.tag_line}
              </strong>
              <p>Ao trocar de perfil, você abre as conversas daquele jogador.</p>
            </div>
          </div>
          {currentFilters && (
            <div className="coach-scope">
              Histórico desta conversa: até {currentFilters.limit} partidas · Set{" "}
              {currentFilters.set_number ?? "sem dados"}
              {currentFilters.patch
                ? ` · ${displayPatch(currentFilters.patch) ? `Patch ${displayPatch(currentFilters.patch)}` : "versão não informada"}`
                : ""}{" "}
              · {currentFilters.queue_id === 1100 ? "Ranqueada" : "Normal"}.
            </div>
          )}
          <div className="coach-transcript" role="log" aria-live="polite" aria-relevant="additions">
            {!detail?.turns.length && (
              <div className="coach-empty">
                <MessageSquare size={32} />
                <h2>Comece pelo seu histórico.</h2>
                <p>
                  {selectedId && !detail
                    ? "Carregando conversa…"
                    : detail
                      ? "Escolha uma pergunta ou escreva a sua. O treinador consulta os dados antes de tirar conclusões."
                      : "Crie uma conversa para revisar suas partidas com o recorte selecionado."}
                </p>
                <div className="coach-suggestions">
                  {suggestions.map((suggestion) => (
                    <button
                      key={suggestion}
                      disabled={!canCompose}
                      onClick={() => setDraft(suggestion)}
                    >
                      {suggestion}
                    </button>
                  ))}
                </div>
              </div>
            )}
            {detail?.turns.map((turn) => (
              <Turn key={turn.id} turn={turn} />
            ))}
            {working && pending && (
              <div className="coach-pending" role="status">
                <LoaderCircle size={19} className="spin" />
                <p>Consultando o histórico e preparando a resposta…</p>
              </div>
            )}
            <div ref={endRef} />
          </div>
          <form className="coach-composer" onSubmit={submit}>
            <label htmlFor="coach-message">Sua pergunta sobre partidas concluídas</label>
            <textarea
              id="coach-message"
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              maxLength={1500}
              rows={3}
              disabled={!canCompose}
              placeholder="O que eu deveria revisar nesta amostra?"
            />
            {waitSeconds > 0 && (
              <p className="help-text" role="status">
                Aguarde {waitSeconds} {waitSeconds === 1 ? "segundo" : "segundos"} para enviar outra
                pergunta.
              </p>
            )}
            <div>
              <span className="help-text">{draft.length}/1500 caracteres</span>
              <button
                className="button button-primary"
                type="submit"
                disabled={!canSend || !draft.trim()}
              >
                <Send size={16} /> Enviar pergunta
              </button>
            </div>
          </form>
        </section>
      </div>
    </>
  );
}

export function CoachView() {
  const { selected, busy, configuration } = usePlayer();
  return (
    <main className="workspace-content" id="main-content">
      <div className="page-heading">
        <div>
          <h1>Treinador IA</h1>
          <p>
            {configuration?.portfolio
              ? "Veja exemplos do Coach interpretando partidas e estatísticas."
              : "Converse sobre suas partidas e encontre seu próximo foco."}
          </p>
        </div>
      </div>
      {configuration?.portfolio ? (
        <PortfolioCoach />
      ) : configuration?.mode === "public_demo" ? (
        <RecordedCoachExample />
      ) : selected ? (
        <CoachSession key={selected.id} player={selected} />
      ) : (
        <>{busy && <p role="status">Preparando seu perfil…</p>}</>
      )}
      <SiteFooter />
    </main>
  );
}
