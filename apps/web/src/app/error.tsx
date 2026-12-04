"use client";

export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <main id="main-content" className="fallback-page">
      <span className="eyebrow">ALOTACTICS</span>
      <h1>Não foi possível carregar esta página.</h1>
      <p>Ocorreu um erro ao abrir o aplicativo. Tente novamente.</p>
      <button className="button button-primary" onClick={reset}>
        Tentar novamente
      </button>
    </main>
  );
}
