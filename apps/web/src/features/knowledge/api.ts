import { request } from "@/shared/http";
import { knowledgeStateSchema, knowledgeSearchSchema } from "@/features/knowledge/contracts";
export const fetchKnowledge = (signal?: AbortSignal) =>
  request("/api/knowledge", knowledgeStateSchema, { signal });
export const indexKnowledge = () =>
  request("/api/knowledge/index", knowledgeStateSchema, { method: "POST" });
export const searchKnowledge = (
  query: string,
  set: number | null,
  patch: string | null,
  category: "methodology" | "fundamentals" | "strategy" | "patch" | null = null,
) =>
  request("/api/knowledge/search", knowledgeSearchSchema, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, set_number: set, patch, category, top_k: 3 }),
  });
