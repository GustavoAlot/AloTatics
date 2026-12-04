import type { Filters } from "@/features/analytics/contracts";
export function analysisQuery(filters: Filters) {
  return {
    limit: filters.limit,
    patch: filters.patch || null,
    set_number: filters.set ? Number(filters.set) : null,
    queue_id: filters.queue,
  };
}
