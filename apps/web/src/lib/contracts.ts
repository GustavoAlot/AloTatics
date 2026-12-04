import { z } from "zod";

export const playerSchema = z.object({
  id: z.string(),
  game_name: z.string(),
  tag_line: z.string(),
  region: z.literal("BR1"),
  source: z.enum(["demo", "riot"]),
  rank: z.string().nullable(),
});
export const aiCapabilitySchema = z.object({
  enabled: z.boolean(),
  reason: z.enum(["ready", "disabled", "missing_key", "missing_model", "private_only"]),
  provider: z.literal("gemini"),
  model: z.string().nullable(),
  max_calls_per_24h: z.number().int(),
});
export const matchSchema = z.object({
  id: z.string(),
  played_at: z.string(),
  patch: z.string(),
  game_version: z.string(),
  set_number: z.number().int(),
  queue_id: z.number().int(),
  game_type: z.string().nullable(),
  placement: z.number().int().min(1),
  level: z.number().int(),
  duration_seconds: z.number(),
  survival_seconds: z.number().nullable(),
  units: z.array(
    z.object({
      character_id: z.string(),
      tier: z.number().int(),
      rarity: z.number().nullable(),
      item_ids: z.array(z.number()),
      item_names: z.array(z.string()),
    }),
  ),
  traits: z.array(
    z.object({
      name: z.string(),
      num_units: z.number().int(),
      tier_current: z.number().int(),
      style: z.number().int(),
    }),
  ),
});
const metricsSchema = z.object({
  match_count: z.number().int().min(0),
  average_placement: z.number().nullable(),
  top_four_rate: z.number().min(0).max(100).nullable(),
  win_rate: z.number().min(0).max(100).nullable(),
});
const groupSchema = metricsSchema.extend({ key: z.string(), label: z.string() });
const frequencySchema = z.array(z.object({ name: z.string(), count: z.number().int().min(0) }));
export const dashboardSchema = z.object({
  player: playerSchema,
  metrics: metricsSchema,
  matches: z.array(matchSchema),
  distribution: z.array(z.number().int()).length(8),
  compositions: z.array(groupSchema),
  patches: z.array(groupSchema),
  traits: frequencySchema,
  units: frequencySchema,
  items: frequencySchema,
  comparison: z.object({
    recent: metricsSchema,
    previous: metricsSchema,
    average_placement_delta: z.number().nullable(),
    top_four_rate_delta: z.number().nullable(),
  }),
  available_patches: z.array(z.string()),
  available_sets: z.array(z.number().int()),
  stored_matches: z.number().int(),
  excluded_matches: z.number().int(),
  synced_at: z.string(),
  limitations: z.array(z.string()),
});
export const configurationSchema = z.object({
  phase: z.literal(5),
  mode: z.enum(["local", "public_demo"]),
  data_provider: z.enum(["demo", "riot"]),
  riot_enabled: z.boolean(),
  default_region: z.literal("BR1"),
  max_matches_per_sync: z.number().int(),
  demo_players: z.array(playerSchema),
  ai: aiCapabilitySchema,
  coach: z.object({
    max_model_calls: z.number().int(),
    max_tool_calls: z.number().int(),
    max_history_turns: z.number().int(),
    max_turns: z.number().int(),
  }),
});
export const syncSchema = z.object({
  player: playerSchema,
  new_matches: z.number().int(),
  total_matches: z.number().int(),
  cached: z.boolean(),
  synced_at: z.string(),
});
export const healthSchema = z.object({
  status: z.literal("ok"),
  service: z.string(),
  version: z.string(),
  environment: z.enum(["development", "test", "production"]),
  data_provider: z.enum(["demo", "riot"]),
  phase: z.literal(5),
});
export type Player = z.infer<typeof playerSchema>;
export type Match = z.infer<typeof matchSchema>;
export type Dashboard = z.infer<typeof dashboardSchema>;
export type Configuration = z.infer<typeof configurationSchema>;
export type Health = z.infer<typeof healthSchema>;
export type Filters = { limit: 10 | 20 | 50; patch: string; set: string; queue: 1090 | 1100 };
export type SyncInput = {
  provider: "demo" | "riot";
  game_name: string;
  tag_line: string;
  region: "BR1";
  limit: 10 | 20 | 50;
};

const evidenceIds = z.array(z.string()).min(1);
const findingSchema = z.object({
  title: z.string(),
  description: z.string(),
  evidence_ids: evidenceIds,
  confidence: z.enum(["limited", "moderate", "strong"]),
});
export const executionSchema = z.object({
  id: z.string(),
  provider: z.literal("gemini"),
  requested_model: z.string(),
  actual_model: z.string().nullable(),
  prompt_id: z.string(),
  prompt_version: z.string(),
  status: z.string(),
  error_code: z.string().nullable(),
  created_at: z.string(),
  latency_ms: z.number().int().min(0),
  context_chars: z.number().int().min(0),
  usage: z.object({
    input_tokens: z.number().nullable(),
    output_tokens: z.number().nullable(),
    thinking_tokens: z.number().nullable(),
    total_tokens: z.number().nullable(),
  }),
  finish_reason: z.string().nullable(),
});
export const diagnosisReportSchema = z.object({
  id: z.string(),
  player_id: z.string(),
  source: z.enum(["demo", "riot"]),
  created_at: z.string(),
  sample_size: z.number().int(),
  filters: z.object({
    limit: z.union([z.literal(10), z.literal(20), z.literal(50)]),
    patch: z.string().nullable(),
    set_number: z.number().nullable(),
    queue_id: z.union([z.literal(1090), z.literal(1100)]),
    refresh: z.boolean(),
  }),
  diagnosis: z.object({
    summary: z.string(),
    strengths: z.array(findingSchema),
    weaknesses: z.array(findingSchema),
    observations: z.array(findingSchema),
    hypotheses: z.array(findingSchema.extend({ confidence: z.literal("limited") })),
    recommendations: z.array(
      z.object({ title: z.string(), action: z.string(), evidence_ids: evidenceIds }),
    ),
    training_plan: z.array(
      z.object({
        focus: z.string(),
        exercise: z.string(),
        success_criterion: z.string(),
        duration_minutes: z.number().int(),
        evidence_ids: evidenceIds,
      }),
    ),
    limitations: z.array(z.string()),
  }),
  evidence: z.array(
    z.object({
      id: z.string(),
      label: z.string(),
      data: z.record(z.string(), z.unknown()),
      match_count: z.number().int(),
    }),
  ),
  execution: executionSchema,
  limitations: z.array(z.string()),
});
export const diagnosisStateSchema = z.object({
  capability: aiCapabilitySchema,
  report: diagnosisReportSchema.nullable(),
  stale: z.boolean(),
  cached: z.boolean(),
  latest_execution: executionSchema.nullable(),
});
export type DiagnosisState = z.infer<typeof diagnosisStateSchema>;
export type DiagnosisReport = z.infer<typeof diagnosisReportSchema>;
export type AIExecution = z.infer<typeof executionSchema>;

const budgetSchema = z.object({
  limit: z.number(),
  reserved: z.number(),
  remaining: z.number(),
  next_available_at: z.string().nullable(),
});
export const labSchema = z.object({
  generation_budget: budgetSchema,
  session_budget: budgetSchema,
  embedding_budget: budgetSchema,
  total_executions: z.number(),
  executions: z.array(
    z.object({
      id: z.string(),
      kind: z.enum(["generation", "embedding"]),
      purpose: z.string(),
      model: z.string(),
      actual_model: z.string().nullable(),
      prompt_version: z.string().nullable(),
      status: z.string(),
      error_code: z.string().nullable(),
      created_at: z.string(),
      latency_ms: z.number(),
      usage: executionSchema.shape.usage,
      context_chars: z.number().nullable(),
      dimensions: z.number().nullable(),
    }),
  ),
  turns: z.array(
    z.object({
      id: z.string(),
      created_at: z.string(),
      status: z.string(),
      model_calls: z.number(),
      tools: z.array(z.string()),
      failed_tools: z.number(),
      retrieved_chunks: z.number(),
      cited_sources: z.number(),
      error_code: z.string().nullable(),
    }),
  ),
  evaluation: z
    .object({
      id: z.string(),
      created_at: z.string(),
      suites: z.array(
        z.object({
          name: z.string(),
          mode: z.string(),
          passed: z.number(),
          total: z.number(),
          cases: z.array(z.object({ id: z.string(), passed: z.boolean() })),
          limitation: z.string(),
        }),
      ),
    })
    .nullable(),
});
export type LabState = z.infer<typeof labSchema>;

export const conversationSchema = z.object({
  id: z.string(),
  player_id: z.string(),
  source: z.enum(["demo", "riot"]),
  title: z.string(),
  filters: diagnosisReportSchema.shape.filters,
  created_at: z.string(),
  updated_at: z.string(),
});
export const knowledgeHitSchema = z.object({
  id: z.string(),
  document_id: z.string(),
  title: z.string(),
  source_url: z.string(),
  source_kind: z.string(),
  set_number: z.number().nullable(),
  patch: z.string().nullable(),
  text: z.string(),
  similarity: z.number(),
  content_hash: z.string(),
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
      category: z.enum(["methodology", "patch"]),
      language: z.literal("pt-BR"),
      set_number: z.number().nullable(),
      patch: z.string().nullable(),
      source_kind: z.enum(["authored", "official_summary"]),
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
  limitation: z.string(),
});
export type KnowledgeHit = z.infer<typeof knowledgeHitSchema>;
export type KnowledgeState = z.infer<typeof knowledgeStateSchema>;
export type KnowledgeSearchResult = z.infer<typeof knowledgeSearchSchema>;
export const coachTurnSchema = z.object({
  id: z.string(),
  request_id: z.string().uuid(),
  message: z.string(),
  status: z.enum(["running", "success", "failed"]),
  created_at: z.string(),
  answer: z
    .object({
      answer: z.string(),
      evidence_status: z.enum(["grounded", "insufficient"]),
      evidence_ids: z.array(z.string()),
      source_ids: z.array(z.string()),
      suggested_exercise: z.string(),
      limitations: z.array(z.string()),
    })
    .nullable(),
  error_code: z.string().nullable(),
  error_message: z.string().nullable(),
  tool_executions: z.array(
    z.object({
      id: z.string(),
      name: z.string(),
      arguments: z.record(z.string(), z.union([z.number(), z.string()])),
      status: z.enum(["success", "error"]),
      error_code: z.string().nullable(),
      latency_ms: z.number().int(),
      result: z.record(z.string(), z.unknown()),
    }),
  ),
  executions: z.array(executionSchema),
  history_turns_used: z.number().int(),
  history_turns_omitted: z.number().int(),
  citations: z.array(knowledgeHitSchema),
});
export const conversationDetailSchema = z.object({
  conversation: conversationSchema,
  turns: z.array(coachTurnSchema),
});
export type Conversation = z.infer<typeof conversationSchema>;
export type ConversationDetail = z.infer<typeof conversationDetailSchema>;
export type CoachTurn = z.infer<typeof coachTurnSchema>;
export const recordedExampleSchema = z.object({
  recorded_at: z.string(),
  label: z.string(),
  question: z.string(),
  answer: coachTurnSchema.shape.answer.unwrap(),
  citations: z.array(knowledgeHitSchema),
  calls: z.array(
    z.object({
      model: z.string(),
      prompt_version: z.string(),
      latency_ms: z.number(),
      usage: executionSchema.shape.usage,
    }),
  ),
});
export type RecordedExample = z.infer<typeof recordedExampleSchema>;
