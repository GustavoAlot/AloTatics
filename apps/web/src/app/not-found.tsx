import Link from "next/link";

export default function NotFound() {
  return (
    <main id="main-content" className="fallback-page">
      <span className="eyebrow">ALOTACTICS · 404</span>
      <h1>Página não encontrada.</h1>
      <p>Volte à visão geral para consultar suas partidas.</p>
      <Link className="button button-primary" href="/overview">
        Abrir visão geral
      </Link>
    </main>
  );
}
