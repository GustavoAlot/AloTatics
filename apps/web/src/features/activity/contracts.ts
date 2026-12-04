import { z } from "zod";
import { executionSchema } from "@/shared/contracts/generation";
export const budgetSchema = z.object({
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
