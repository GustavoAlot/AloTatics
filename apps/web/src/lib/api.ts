import { z } from "zod";
import {
  configurationSchema,
  labSchema,
  recordedExampleSchema,
  knowledgeStateSchema,
  knowledgeSearchSchema,
  conversationSchema,
  conversationDetailSchema,
  coachTurnSchema,
  diagnosisStateSchema,
  dashboardSchema,
  healthSchema,
  matchSchema,
  playerSchema,
  syncSchema,
  type Filters,
  type SyncInput,
} from "./contracts";
export type { Health } from "./contracts";
export const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export class ApiError extends Error {
  constructor(
    message: string,
    public code: string,
    public retryAfter: number | null = null,
  ) {
    super(message);
  }
}
async function request<T extends z.ZodType>(
  path: string,
  schema: T,
  init: RequestInit = {},
): Promise<z.output<T>> {
  const controller = new AbortController();
  const abort = () => controller.abort();
  init.signal?.addEventListener("abort", abort, { once: true });
  if (init.signal?.aborted) controller.abort();
  const timeout = setTimeout(
    abort,
    path.endsWith("/sync")
      ? 190000
      : path.startsWith("/api/knowledge/") && init.method === "POST"
        ? 130000
        : path.endsWith("/messages") && init.method === "POST"
          ? 190000
          : path.endsWith("/diagnosis") && init.method === "POST"
            ? 130000
            : 10000,
  );
  try {
    const base = new URL(API_URL);
    if (!["http:", "https:"].includes(base.protocol) || base.username || base.password)
      throw new ApiError("O serviço está indisponível no momento.", "invalid_url");
    const headers = new Headers(init.headers);
    if (
      typeof window !== "undefined" &&
      (path.startsWith("/api/lab") ||
        (init.method === "POST" && (path.endsWith("/diagnosis") || path.endsWith("/messages"))))
    ) {
      let session = "";
      try {
        session = localStorage.getItem("alotactics.session") || crypto.randomUUID();
        localStorage.setItem("alotactics.session", session);
      } catch {
        session = crypto.randomUUID();
      }
      headers.set("X-Session-ID", session);
    }
    const response = await fetch(`${API_URL.replace(/\/$/, "")}${path}`, {
      ...init,
      headers,
      signal: controller.signal,
      credentials: "omit",
      cache: "no-store",
    });
    const payload: unknown = await response.json();
    if (!response.ok) {
      const parsed = z
        .object({ error: z.object({ message: z.string(), code: z.string() }) })
        .safeParse(payload);
      const retry = Number(response.headers.get("Retry-After"));
      throw new ApiError(
        parsed.success ? parsed.data.error.message : "Não foi possível concluir a consulta.",
        parsed.success ? parsed.data.error.code : "http_error",
        Number.isFinite(retry) && retry > 0 ? retry : null,
      );
    }
    const parsed = schema.safeParse(payload);
    if (!parsed.success)
      throw new ApiError(
        "Não foi possível carregar os dados. Tente novamente em instantes.",
        "invalid_response",
      );
    return parsed.data;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    throw new ApiError(
      controller.signal.aborted
        ? "A consulta demorou demais ou foi cancelada. Tente novamente."
        : "Não foi possível conectar ao serviço. Tente novamente em instantes.",
      controller.signal.aborted ? "timeout" : "offline",
    );
  } finally {
    clearTimeout(timeout);
    init.signal?.removeEventListener("abort", abort);
  }
}
export const fetchHealth = (signal: AbortSignal) => request("/health", healthSchema, { signal });
export const fetchLab = (offset: number, kind: string, status: string, signal?: AbortSignal) => {
  const params = new URLSearchParams({ limit: "25", offset: String(offset) });
  if (kind) params.set("kind", kind);
  if (status) params.set("status", status);
  return request(`/api/lab?${params}`, labSchema, { signal });
};
export const fetchRecordedExample = (signal?: AbortSignal) =>
  request("/api/demo/coach-example", recordedExampleSchema, { signal });
export const fetchKnowledge = (signal?: AbortSignal) =>
  request("/api/knowledge", knowledgeStateSchema, { signal });
export const indexKnowledge = () =>
  request("/api/knowledge/index", knowledgeStateSchema, { method: "POST" });
export const searchKnowledge = (
  query: string,
  set: number | null,
  patch: string | null,
  category: "methodology" | "patch" | null = null,
) =>
  request("/api/knowledge/search", knowledgeSearchSchema, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, set_number: set, patch, category, top_k: 3 }),
  });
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
export function fetchDashboard(id: string, filters: Filters, signal?: AbortSignal) {
  const params = new URLSearchParams({
    limit: String(filters.limit),
    queue_id: String(filters.queue),
  });
  if (filters.patch) params.set("patch", filters.patch);
  if (filters.set) params.set("set_number", filters.set);
  return request(`/api/players/${encodeURIComponent(id)}/dashboard?${params}`, dashboardSchema, {
    signal,
  });
}
export const fetchMatch = (playerId: string, matchId: string, signal?: AbortSignal) =>
  request(
    `/api/players/${encodeURIComponent(playerId)}/matches/${encodeURIComponent(matchId)}`,
    matchSchema,
    { signal },
  );

function diagnosisQuery(filters: Filters) {
  return {
    limit: filters.limit,
    patch: filters.patch || null,
    set_number: filters.set ? Number(filters.set) : null,
    queue_id: filters.queue,
  };
}
export function fetchDiagnosis(playerId: string, filters: Filters, signal?: AbortSignal) {
  const params = new URLSearchParams({
    limit: String(filters.limit),
    queue_id: String(filters.queue),
  });
  if (filters.patch) params.set("patch", filters.patch);
  if (filters.set) params.set("set_number", filters.set);
  return request(
    `/api/players/${encodeURIComponent(playerId)}/diagnosis?${params}`,
    diagnosisStateSchema,
    { signal },
  );
}
export function generateDiagnosis(playerId: string, filters: Filters, refresh = false) {
  return request(`/api/players/${encodeURIComponent(playerId)}/diagnosis`, diagnosisStateSchema, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...diagnosisQuery(filters), refresh }),
  });
}

function conversationsPath(playerId: string) {
  return `/api/players/${encodeURIComponent(playerId)}/conversations`;
}
export const fetchConversations = (playerId: string, signal?: AbortSignal) =>
  request(conversationsPath(playerId), z.array(conversationSchema), { signal });
export const fetchConversation = (playerId: string, id: string, signal?: AbortSignal) =>
  request(`${conversationsPath(playerId)}/${encodeURIComponent(id)}`, conversationDetailSchema, {
    signal,
  });
export const createConversation = (playerId: string, filters: Filters) =>
  request(conversationsPath(playerId), conversationSchema, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ filters: { ...diagnosisQuery(filters), refresh: false } }),
  });
export const sendCoachMessage = (
  playerId: string,
  conversationId: string,
  message: { request_id: string; message: string },
) =>
  request(
    `${conversationsPath(playerId)}/${encodeURIComponent(conversationId)}/messages`,
    coachTurnSchema,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(message),
    },
  );
