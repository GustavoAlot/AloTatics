"use client";
import { usePlayer } from "@/features/players/player-provider";
export function FilterBar() {
  const { dashboard, filters, busy, profileLocked, changeFilters } = usePlayer();
  return (
    <div className="data-filters">
      <label>
        Partidas
        <select
          value={filters.limit}
          disabled={busy || profileLocked}
          onChange={(event) =>
            changeFilters({ ...filters, limit: Number(event.target.value) as 10 | 20 | 50 })
          }
        >
          {([10, 20, 50] as const).map((count) => (
            <option value={count} key={count}>
              {count} partidas
            </option>
          ))}
        </select>
      </label>
      <label>
        Fila
        <select
          disabled={busy || profileLocked}
          value={filters.queue}
          onChange={(e) =>
            changeFilters({
              ...filters,
              queue: Number(e.target.value) as 1090 | 1100,
              patch: "",
              set: "",
            })
          }
        >
          <option value={1100}>TFT ranqueada</option>
          <option value={1090}>TFT normal</option>
        </select>
      </label>
      <label>
        Set
        <select
          disabled={busy || profileLocked}
          value={filters.set}
          onChange={(e) => changeFilters({ ...filters, set: e.target.value, patch: "" })}
        >
          <option value="">Mais recente no histórico</option>
          {dashboard?.available_sets.map((set) => (
            <option value={set} key={set}>
              Set {set}
            </option>
          ))}
        </select>
      </label>
      <label>
        Patch
        <select
          disabled={busy || profileLocked}
          value={filters.patch}
          onChange={(e) => changeFilters({ ...filters, patch: e.target.value })}
        >
          <option value="">Todos os patches deste set</option>
          {dashboard?.available_patches.map((patch) => (
            <option value={patch} key={patch}>
              {patch}
            </option>
          ))}
        </select>
      </label>
      <p>
        {dashboard
          ? `${dashboard.metrics.match_count} exibidas · ${dashboard.stored_matches} salvas`
          : busy
            ? "Carregando dados…"
            : "Sem histórico carregado"}
      </p>
    </div>
  );
}
