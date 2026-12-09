"use client";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { ApiError } from "@/shared/http";
import { isPortfolioDeployment, waitForPortfolioApi } from "@/shared/readiness";
import { fetchConfiguration, fetchPlayers, syncPlayer } from "@/features/players/api";
import { fetchDashboard } from "@/features/analytics/api";
import type { Configuration, Player, SyncInput } from "@/features/players/contracts";
import type { Dashboard, Filters } from "@/features/analytics/contracts";
const initialFilters: Filters = { limit: 20, patch: "", set: "", queue: 1100 };
type PlayerState = {
  configuration: Configuration | null;
  dashboard: Dashboard | null;
  selected: Player | null;
  saved: Player[];
  filters: Filters;
  busy: boolean;
  profileLocked: boolean;
  setProfileLocked: (locked: boolean) => void;
  error: ApiError | null;
  note: string;
  select: (player: Player) => void;
  synchronize: (input: SyncInput) => Promise<void>;
  changeFilters: (next: Filters) => void;
  retry: () => void;
};
const PlayerContext = createContext<PlayerState | null>(null);
export function PlayerProvider({ children }: { children: ReactNode }) {
  const [configuration, setConfiguration] = useState<Configuration | null>(null);
  const [dashboard, setDashboard] = useState<Dashboard | null>(null);
  const [selected, setSelected] = useState<Player | null>(null);
  const [saved, setSaved] = useState<Player[]>([]);
  const [filters, setFilters] = useState(initialFilters);
  const [busy, setBusy] = useState(true);
  const [profileLocked, setProfileLocked] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [note, setNote] = useState("");
  const [revision, setRevision] = useState(0);
  const [bootstrap, setBootstrap] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    async function initialize() {
      try {
        if (isPortfolioDeployment()) await waitForPortfolioApi(controller.signal);
        const config = await fetchConfiguration(controller.signal);
        if (
          isPortfolioDeployment() &&
          (config.mode !== "public_demo" ||
            !config.portfolio ||
            config.ai.enabled ||
            config.riot_enabled)
        )
          throw new ApiError("O servidor não corresponde à demonstração pública.", "wrong_service");
        const demos = await fetchPlayers("demo", controller.signal);
        const real = config.riot_enabled ? await fetchPlayers("riot", controller.signal) : [];
        if (!active) return;
        setConfiguration(config);
        const published = config.published_players ?? [];
        setSaved([...demos, ...real, ...published]);
        let remembered: string | null = null;
        try {
          remembered = localStorage.getItem("alotactics.activePlayer");
        } catch {}
        const cached = [...demos, ...real, ...published].find((p) => p.id === remembered);
        if (cached) {
          setSelected(cached);
          return;
        }
        if (published[0]) {
          setSelected(published[0]);
          return;
        }
        const first = config.demo_players[0];
        if (!first) {
          setBusy(false);
          return;
        }
        const result = await syncPlayer(
          {
            provider: "demo",
            game_name: first.game_name,
            tag_line: first.tag_line,
            region: "BR1",
            limit: 20,
          },
          controller.signal,
        );
        if (active) {
          setSelected(result.player);
          setSaved((existing) => [
            ...existing.filter((p) => p.id !== result.player.id),
            result.player,
          ]);
        }
      } catch (caught) {
        if (active) {
          setError(
            caught instanceof ApiError
              ? caught
              : new ApiError("Não foi possível carregar os perfis.", "offline"),
          );
          setBusy(false);
        }
      }
    }
    void initialize();
    return () => {
      active = false;
      controller.abort();
    };
  }, [bootstrap]);
  useEffect(() => {
    if (!selected) return;
    const controller = new AbortController();
    let active = true;
    fetchDashboard(selected.id, filters, controller.signal)
      .then((result) => {
        if (active) {
          setDashboard(result);
          setError(null);
        }
      })
      .catch((caught) => {
        if (active)
          setError(
            caught instanceof ApiError
              ? caught
              : new ApiError("Falha ao carregar o histórico.", "offline"),
          );
      })
      .finally(() => {
        if (active) setBusy(false);
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, [selected, filters, revision]);
  function select(player: Player) {
    setBusy(true);
    setError(null);
    setDashboard(null);
    setNote("");
    setFilters(initialFilters);
    setSelected(player);
    setRevision((r) => r + 1);
    try {
      localStorage.setItem("alotactics.activePlayer", player.id);
    } catch {}
  }
  async function synchronize(input: SyncInput) {
    setBusy(true);
    setError(null);
    setNote("Atualizando partidas… Isso pode levar alguns instantes.");
    try {
      const result = await syncPlayer(input);
      setSaved((existing) => [...existing.filter((p) => p.id !== result.player.id), result.player]);
      setSelected(result.player);
      setFilters({ ...initialFilters, limit: input.limit });
      setDashboard(null);
      setRevision((r) => r + 1);
      setNote(
        result.cached
          ? "Suas partidas estão atualizadas."
          : `${result.new_matches} partidas novas encontradas.`,
      );
      try {
        localStorage.setItem("alotactics.activePlayer", result.player.id);
      } catch {}
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? caught
          : new ApiError("Não foi possível sincronizar.", "sync_error"),
      );
      setNote("A sincronização falhou. O histórico carregado anteriormente foi preservado.");
      setBusy(false);
    }
  }
  function changeFilters(next: Filters) {
    setBusy(true);
    setDashboard(null);
    setError(null);
    setFilters(next);
  }
  function retry() {
    setBusy(true);
    setError(null);
    if (selected) setRevision((r) => r + 1);
    else setBootstrap((r) => r + 1);
  }
  return (
    <PlayerContext.Provider
      value={{
        configuration,
        dashboard,
        selected,
        saved,
        filters,
        busy,
        profileLocked,
        setProfileLocked,
        error,
        note,
        select,
        synchronize,
        changeFilters,
        retry,
      }}
    >
      {children}
    </PlayerContext.Provider>
  );
}
export function usePlayer() {
  const state = useContext(PlayerContext);
  if (!state) throw new Error("PlayerProvider missing");
  return state;
}
