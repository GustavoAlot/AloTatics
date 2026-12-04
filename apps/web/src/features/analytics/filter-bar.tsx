"use client";
import { usePlayer } from "@/features/players/player-provider";
import { displayPatch } from "@/shared/presentation";
export function FilterBar() {
  const { dashboard, filters, busy, profileLocked, changeFilters } = usePlayer();
  const knownPatches = dashboard?.available_patches.filter((patch) => displayPatch(patch)) ?? [];
  const selectedUnknownPatch = Boolean(filters.patch && !displayPatch(filters.patch));
  return (
    <div className="data-filters" aria-label="Filtros de partidas">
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
          <option value="">
            {!filters.set && dashboard?.matches[0]
              ? `Set ${dashboard.matches[0].set_number} (mais recente)`
              : "Mais recente"}
          </option>
          {dashboard?.available_sets.map((set) => (
            <option value={set} key={set}>
              Set {set}
            </option>
          ))}
        </select>
      </label>
      {(knownPatches.length > 0 || selectedUnknownPatch) && (
        <label>
          Patch
          <select
            disabled={busy || profileLocked}
            value={filters.patch}
            onChange={(e) => changeFilters({ ...filters, patch: e.target.value })}
          >
            <option value="">Todas as versões</option>
            {selectedUnknownPatch && <option value={filters.patch}>Versão não informada</option>}
            {knownPatches.map((patch) => (
              <option value={patch} key={patch}>
                {displayPatch(patch)}
              </option>
            ))}
          </select>
        </label>
      )}
    </div>
  );
}
