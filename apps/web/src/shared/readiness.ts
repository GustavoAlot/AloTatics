import { ApiError, API_URL } from "@/shared/http";

export function isPortfolioDeployment() {
  return process.env.NEXT_PUBLIC_PORTFOLIO_MODE === "true";
}

function pause(milliseconds: number, signal: AbortSignal) {
  return new Promise<void>((resolve, reject) => {
    const abort = () => {
      clearTimeout(timer);
      reject(new ApiError("Carregamento cancelado.", "cancelled"));
    };
    const timer = setTimeout(() => {
      signal.removeEventListener("abort", abort);
      resolve();
    }, milliseconds);
    signal.addEventListener("abort", abort, { once: true });
    if (signal.aborted) abort();
  });
}

export async function waitForPortfolioApi(signal: AbortSignal) {
  const base = new URL(API_URL);
  if (!["http:", "https:"].includes(base.protocol) || base.username || base.password)
    throw new ApiError("Endereço da demonstração inválido.", "invalid_url");
  const deadline = Date.now() + 90000;
  for (let attempt = 0; attempt < 31 && Date.now() < deadline; attempt += 1) {
    if (signal.aborted) throw new ApiError("Carregamento cancelado.", "cancelled");
    const controller = new AbortController();
    const abort = () => controller.abort();
    signal.addEventListener("abort", abort, { once: true });
    const timer = setTimeout(abort, Math.min(10000, deadline - Date.now()));
    try {
      const response = await fetch(`${API_URL.replace(/\/$/, "")}/health/ready`, {
        signal: controller.signal,
        credentials: "omit",
        cache: "no-store",
      });
      if ([401, 403, 404].includes(response.status))
        throw new ApiError("A demonstração não está disponível neste endereço.", "unavailable");
      if (response.ok && response.headers.get("content-type")?.includes("application/json")) {
        const body: unknown = await response.json();
        if (typeof body === "object" && body !== null && "status" in body && "schema" in body) {
          if (body.status === "ready" && body.schema === "portfolio-v1") return;
          throw new ApiError("O servidor não corresponde à demonstração pública.", "wrong_service");
        }
      }
    } catch (error) {
      if (error instanceof ApiError) throw error;
      // Only readiness GETs are repeated; generation/sync calls never enter this loop.
    } finally {
      clearTimeout(timer);
      signal.removeEventListener("abort", abort);
    }
    const remaining = deadline - Date.now();
    if (remaining > 0) await pause(Math.min(3000, remaining), signal);
  }
  throw new ApiError(
    "A demonstração demorou a iniciar. Aguarde um pouco e clique em Recarregar perfis.",
    "service_warming_up",
  );
}
