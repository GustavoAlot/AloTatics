import { z } from "zod";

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
export async function request<T extends z.ZodType>(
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
