import Link from "next/link";

export function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <Link href="/" className="brand" aria-label="AloTactics, página inicial">
      <svg viewBox="0 0 40 40" fill="none" aria-hidden="true">
        <path d="m20 3 15 9v17l-15 9-15-9V12Z" stroke="currentColor" strokeWidth="1.6" />
        <path d="m20 11 10 18H10Z" fill="currentColor" />
        <path d="m20 18 4 7h-8Z" fill="#15131c" />
      </svg>
      <span>
        Alo<span className="brand-accent">Tactics</span>
        {!compact && <small>Play smarter. Climb higher.</small>}
      </span>
    </Link>
  );
}
