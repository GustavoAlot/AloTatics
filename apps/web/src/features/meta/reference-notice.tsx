import type { MetaReferenceNotice } from "@/features/meta/contracts";
import { date } from "@/shared/format";

export function ReferenceNotice({ reference }: { reference?: MetaReferenceNotice | null }) {
  if (!reference) return null;
  return (
    <aside className="notice" aria-label="Referência estatística usada">
      <p>
        <strong>Referência usada: {reference.game_count} partidas de alto elo BR.</strong> Set{" "}
        {reference.set_number} ·{" "}
        {reference.patch ? `Patch ${reference.patch}` : "Patch não informado pela Riot"}. Atualizada
        em {date(reference.updated_at)}.{reference.stale && " Os dados podem estar desatualizados."}
      </p>
    </aside>
  );
}
