"use client";
import { useEffect, useState } from "react";
import { fetchKnowledge } from "@/features/knowledge/api";
import type { KnowledgeState } from "@/features/knowledge/contracts";
import { SiteFooter } from "@/shared/components/site-footer";

/** Preserve existing citation URLs as read-only reference pages. No indexing/search controls. */
export function KnowledgeView() {
  const [state, setState] = useState<KnowledgeState | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    fetchKnowledge(controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) setState(result);
      })
      .catch((caught: unknown) => {
        if (!controller.signal.aborted)
          setError(
            caught instanceof Error ? caught.message : "Não foi possível carregar as referências.",
          );
      });
    return () => controller.abort();
  }, []);
  useEffect(() => {
    if (state && window.location.hash)
      document.getElementById(decodeURIComponent(window.location.hash.slice(1)))?.scrollIntoView();
  }, [state]);
  return (
    <main className="workspace-content" id="main-content">
      <div className="page-heading">
        <div>
          <h1>Referências</h1>
          <p>Textos de apoio às orientações do treinador.</p>
        </div>
      </div>
      {error && <p role="alert">{error}</p>}
      {!state && !error && <p role="status">Carregando referências…</p>}
      {state?.documents.map((document) => (
        <article className="panel reference-note" key={document.id} id={`document-${document.id}`}>
          <h2>{document.title}</h2>
          <p>{document.body}</p>
          <small>
            {document.attribution}
            {document.set_number ? ` · Set ${document.set_number}` : ""}
            {document.patch ? ` · Patch ${document.patch}` : ""}
          </small>
          {document.source_kind === "official_summary" && (
            <p>
              <a className="text-link" href={document.source_url} target="_blank" rel="noreferrer">
                Consultar fonte original
              </a>
            </p>
          )}
        </article>
      ))}
      <SiteFooter />
    </main>
  );
}
