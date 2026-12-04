export default function Loading() {
  return (
    <main
      id="main-content"
      className="route-loading"
      aria-busy="true"
      aria-label="Carregando AloTactics"
    >
      <div className="skeleton skeleton-title" />
      <div className="skeleton skeleton-copy" />
      <div className="skeleton skeleton-panel" />
      <span>Preparando seu workspace…</span>
    </main>
  );
}
