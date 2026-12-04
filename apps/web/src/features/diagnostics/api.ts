import type { Filters } from "@/features/analytics/contracts";
import { request } from "@/shared/http";
import { diagnosisStateSchema } from "@/features/diagnostics/contracts";
import { analysisQuery } from "@/features/analytics/query";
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
    body: JSON.stringify({ ...analysisQuery(filters), refresh }),
  });
}
