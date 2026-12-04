import { z } from "zod";
import { request } from "@/shared/http";
import {
  configurationSchema,
  playerSchema,
  syncSchema,
  matchSchema,
} from "@/features/players/contracts";
import type { SyncInput } from "@/features/players/contracts";
export const fetchConfiguration = (signal?: AbortSignal) =>
  request("/api/config", configurationSchema, { signal });
export const fetchPlayers = (source: "demo" | "riot", signal?: AbortSignal) =>
  request(`/api/players?source=${source}`, z.array(playerSchema), { signal });
export const syncPlayer = (input: SyncInput, signal?: AbortSignal) =>
  request("/api/players/sync", syncSchema, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
    signal,
  });
export const fetchMatch = (playerId: string, matchId: string, signal?: AbortSignal) =>
  request(
    `/api/players/${encodeURIComponent(playerId)}/matches/${encodeURIComponent(matchId)}`,
    matchSchema,
    { signal },
  );
