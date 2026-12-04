import { z } from "zod";
import { executionSchema, aiCapabilitySchema } from "@/shared/contracts/generation";
export const evidenceIds = z.array(z.string()).min(1);
export const findingSchema = z.object({
  title: z.string(),
  description: z.string(),
  evidence_ids: evidenceIds,
  confidence: z.enum(["limited", "moderate", "strong"]),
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
