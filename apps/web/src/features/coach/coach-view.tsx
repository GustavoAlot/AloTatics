"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import Link from "next/link";
import { LoaderCircle, MessageSquare, Plus, Send } from "lucide-react";
import { ApiError } from "@/shared/http";
import {
  createConversation,
  fetchConversation,
  fetchConversations,
  sendCoachMessage,
} from "@/features/coach/api";
import { displayAnalysisText } from "@/shared/presentation";
import type { CoachTurn, Conversation, ConversationDetail } from "@/features/coach/contracts";
import { usePlayer } from "@/features/players/player-provider";
import { date } from "@/shared/format";
import { FilterBar } from "@/features/analytics/filter-bar";
import { SiteFooter } from "@/shared/components/site-footer";
import { RecordedCoachExample } from "@/features/demo/recorded-example";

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
            {turn.answer.evidence_status !== "grounded" && (
              <p className="help-text">Há poucos dados para uma conclusão sobre esta pergunta.</p>
            )}
            <p className="coach-answer-text">{displayAnalysisText(turn.answer.answer)}</p>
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

function CoachSession({ playerId }: { playerId: string }) {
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
      setDraft("");
    } catch (caught) {
      if (mounted.current) setError(caught as ApiError);
    } finally {
      if (mounted.current) setWorking(false);
    }
  }
  function submit(event: FormEvent) {
    event.preventDefault();
    if (draft.trim() && !working && !pending)
      void send({ request_id: crypto.randomUUID(), message: draft.trim() });
  }
  const canSend =
    !!configuration?.ai.enabled &&
    !!detail &&
    !working &&
    !pending &&
    detail.turns.length < (configuration?.coach.max_turns ?? 30);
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
          <p>
            {error.message}
            {error.retryAfter ? ` Aguarde ${error.retryAfter} segundos.` : ""}
          </p>
          {pending ? (
            <button className="text-button" disabled={working} onClick={() => void send(pending)}>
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
            <span className="phase-label">{conversations.length}/50</span>
          </div>
          <button
            className="button button-secondary"
            disabled={working || loading || !!pending}
            onClick={() => void newConversation()}
          >
            <Plus size={16} /> Nova conversa
          </button>
          <p className="help-text">Os filtros acima definem o recorte de uma nova conversa.</p>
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
            <span className="tag">
              {detail?.conversation.source === "riot" ? "HISTÓRICO RIOT" : "DEMO"}
            </span>
          </div>
          {currentFilters && (
            <div className="coach-scope">
              Histórico desta conversa: até {currentFilters.limit} partidas · Set{" "}
              {currentFilters.set_number ?? "sem dados"} ·{" "}
              {currentFilters.patch || "todos os patches"} ·{" "}
              {currentFilters.queue_id === 1100 ? "Ranqueada" : "Normal"}.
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
                      disabled={!canSend}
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
              disabled={!canSend}
              placeholder="O que eu deveria revisar nesta amostra?"
            />
            <div>
              <span className="help-text">
                {draft.length}/1500 · {detail?.turns.length ?? 0}/
                {configuration?.coach.max_turns ?? 30} envios
              </span>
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
          <span className="eyebrow">ALOTACTICS COACH</span>
          <h1>Uma pergunta, um próximo passo.</h1>
          <p>Tire dúvidas sobre suas partidas e encontre o próximo foco para melhorar.</p>
        </div>
      </div>
      {configuration?.mode === "public_demo" ? (
        <RecordedCoachExample />
      ) : selected ? (
        <CoachSession key={selected.id} playerId={selected.id} />
      ) : (
        <>{busy && <p role="status">Preparando seu perfil…</p>}</>
      )}
      <SiteFooter />
    </main>
  );
}
