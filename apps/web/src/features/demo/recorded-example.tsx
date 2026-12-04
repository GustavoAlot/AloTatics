"use client";
import { useEffect, useState } from "react";
import { fetchRecordedExample } from "@/features/demo/api";
import type { ApiError } from "@/shared/http";
import type { RecordedExample } from "@/features/demo/contracts";
import { displayAnalysisText } from "@/shared/presentation";

export function RecordedCoachExample() {
  const [example, setExample] = useState<RecordedExample | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    fetchRecordedExample(controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) setExample(result);
      })
      .catch((caught) => {
        if (!controller.signal.aborted) setError(caught);
      });
    return () => controller.abort();
  }, []);
  return (
    <section className="panel recorded-example">
      <span className="tag">EXEMPLO GRAVADO · DADOS FICTÍCIOS</span>
      <h2>Uma conversa com o treinador.</h2>
      <p>
        Veja uma resposta de exemplo para um perfil demo. Esta demonstração não permite enviar novas
        perguntas.
      </p>
      {error && <p role="alert">{error.message}</p>}
      {!example && !error && <p role="status">Carregando exemplo…</p>}
      {example && (
        <>
          <div className="coach-question">
            <span>PERGUNTA DE EXEMPLO</span>
            <p>{example.question}</p>
          </div>
          <p className="coach-answer-text">{displayAnalysisText(example.answer.answer)}</p>
          {example.answer.suggested_exercise && (
            <div className="coach-exercise">
              <strong>Próximo passo</strong>
              <p>{displayAnalysisText(example.answer.suggested_exercise)}</p>
            </div>
          )}
        </>
      )}
    </section>
  );
}
