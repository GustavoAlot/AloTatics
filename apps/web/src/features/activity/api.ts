import { request } from "@/shared/http";
import { labSchema } from "@/features/activity/contracts";
export const fetchLab = (offset: number, kind: string, status: string, signal?: AbortSignal) => {
  const params = new URLSearchParams({ limit: "25", offset: String(offset) });
  if (kind) params.set("kind", kind);
  if (status) params.set("status", status);
  return request(`/api/lab?${params}`, labSchema, { signal });
};
