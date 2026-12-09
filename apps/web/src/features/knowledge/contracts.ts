import { z } from "zod";

export const knowledgeHitSchema = z.object({
  id: z.string(),
  document_id: z.string(),
  title: z.string(),
  source_url: z.string(),
  source_kind: z.string(),
  set_number: z.number().nullable(),
  patch: z.string().nullable(),
  text: z.string(),
  similarity: z.number().nullable(),
  content_hash: z.string(),
  retrieval_method: z.enum(["semantic", "lexical"]).default("semantic"),
  lexical_score: z.number().nullable().optional(),
});
export const knowledgeStateSchema = z.object({
  enabled: z.boolean(),
  model: z.string().nullable(),
  dimensions: z.number().int(),
  backend: z.enum(["sqlite_exact_cosine", "postgresql_pgvector"]),
  indexed_chunks: z.number().int(),
  expected_chunks: z.number().int(),
  ready: z.boolean(),
  documents: z.array(
    z.object({
      id: z.string(),
      title: z.string(),
      source_url: z.string(),
      attribution: z.string(),
      authorization: z.string(),
      category: z.enum(["methodology", "fundamentals", "strategy", "patch"]),
      language: z.literal("pt-BR"),
      set_number: z.number().nullable(),
      patch: z.string().nullable(),
      source_kind: z.enum(["authored", "official_summary", "provided_summary"]),
      reviewed_at: z.string(),
      body: z.string(),
    }),
  ),
  latest_execution: z
    .object({
      id: z.string(),
      purpose: z.enum(["documents", "query"]),
      model: z.string(),
      dimensions: z.number().int(),
      status: z.enum(["running", "success", "failed"]),
      created_at: z.string(),
      latency_ms: z.number(),
      input_tokens: z.number().nullable(),
      error_code: z.string().nullable(),
    })
    .nullable(),
});
export const knowledgeSearchSchema = z.object({
  status: z.enum(["ok", "no_evidence", "not_indexed", "unavailable"]),
  hits: z.array(knowledgeHitSchema),
  model: z.string().nullable(),
  dimensions: z.number(),
  query_cached: z.boolean(),
  method: z.enum(["semantic", "lexical", "hybrid", "none"]).default("semantic"),
  fallback_reason: z.string().nullable().optional(),
  limitation: z.string(),
});
export type KnowledgeHit = z.infer<typeof knowledgeHitSchema>;
export type KnowledgeState = z.infer<typeof knowledgeStateSchema>;
export type KnowledgeSearchResult = z.infer<typeof knowledgeSearchSchema>;
