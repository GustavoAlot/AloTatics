import { z } from "zod";

export const aiCapabilitySchema = z.object({
  enabled: z.boolean(),
  reason: z.enum(["ready", "disabled", "missing_key", "missing_model", "private_only"]),
  provider: z.literal("gemini"),
  model: z.string().nullable(),
  max_calls_per_24h: z.number().int(),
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
export type AIExecution = z.infer<typeof executionSchema>;
