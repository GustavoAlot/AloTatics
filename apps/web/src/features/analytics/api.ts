import type { Filters } from "@/features/analytics/contracts";
import { request } from "@/shared/http";
import { dashboardSchema } from "@/features/analytics/contracts";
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
