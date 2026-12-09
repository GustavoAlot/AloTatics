"use client";
import { useState } from "react";
import { MessageSquare } from "lucide-react";
import { publishedConversationsSchema } from "@/features/demo/portfolio-contracts";
import { usePortfolioResource } from "@/features/demo/use-portfolio-resource";
import { PortfolioNotice } from "@/features/demo/portfolio-notice";
import { ReferenceNotice } from "@/features/meta/reference-notice";
import { usePlayer } from "@/features/players/player-provider";
import { displayAnalysisText } from "@/shared/presentation";
import { date } from "@/shared/format";

export function PortfolioCoach() {
  const { selected } = usePlayer();
  const { data, loading, error } = usePortfolioResource(
    "/api/portfolio/conversations",
    publishedConversationsSchema,
  );
  const [selectedId, setSelectedId] = useState("");
  const conversation = data?.find((item) => item.id === selectedId) ?? data?.[0];
  return (
    <>
      <PortfolioNotice />
      <section className="panel portfolio-instructions">
        <h2>Explore conversas com o Coach</h2>
        <p>
          Escolha um exemplo abaixo para ver como o Coach interpreta partidas e consulta a
          referência estatística. São trechos de conversas reais, com tentativas que falharam
          omitidas. O texto e as datas das respostas foram preservados.
        </p>
        <p className="help-text">
          A conversa interativa funciona no ambiente local do projeto. Nesta demonstração, você pode
          ler os exemplos sem enviar perguntas ao Gemini.
        </p>
      </section>
      {loading && <p role="status">Carregando conversas gravadas…</p>}
      {error && <p role="alert">{error}</p>}
      {conversation && (
        <div className="coach-layout">
          <aside className="panel coach-conversations">
            <div className="panel-heading">
              <h2>Conversas gravadas</h2>
            </div>
            <div className="coach-conversation-list">
              {data?.map((item) => (
                <button
                  key={item.id}
                  aria-pressed={item.id === conversation.id}
                  onClick={() => setSelectedId(item.id)}
                >
                  <MessageSquare size={17} aria-hidden="true" />
                  <span>
                    {item.title}
                    <small>{item.turns.length} respostas salvas</small>
                  </span>
                </button>
              ))}
            </div>
          </aside>
          <section className="panel coach-chat" aria-label="Conversa gravada">
            <div className="panel-heading">
              <h2>Jogador desta conversa</h2>
              <span className="tag">GRAVADA</span>
            </div>
            <div className="coach-player-context">
              <div>
                <strong>
                  {selected?.game_name}#{selected?.tag_line}
                </strong>
                <p>
                  Recorte original: até {conversation.filters.limit} partidas · Set{" "}
                  {conversation.filters.set_number ?? "não informado"}.
                </p>
              </div>
            </div>
            <div className="coach-transcript portfolio-transcript">
              {conversation.turns.map((turn, index) => (
                <article className="coach-turn" key={`${conversation.id}-${index}`}>
                  <div className="coach-question">
                    <span>JOGADOR</span>
                    <p>{turn.question}</p>
                  </div>
                  <div className="coach-answer">
                    <span className="eyebrow">ALOTACTICS COACH</span>
                    <p className="coach-answer-text">{displayAnalysisText(turn.answer)}</p>
                    <ReferenceNotice reference={turn.meta_reference} />
                    {turn.suggested_exercise && (
                      <div className="coach-exercise">
                        <strong>Próximo passo</strong>
                        <p>{displayAnalysisText(turn.suggested_exercise)}</p>
                      </div>
                    )}
                    <p className="help-text">Resposta gravada em {date(turn.created_at)}.</p>
                  </div>
                </article>
              ))}
            </div>
          </section>
        </div>
      )}
    </>
  );
}
