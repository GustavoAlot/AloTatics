import { z } from "zod";
import { diagnosisReportSchema } from "@/features/diagnostics/contracts";
import { executionSchema } from "@/shared/contracts/generation";
import { knowledgeHitSchema } from "@/features/knowledge/contracts";
export const conversationSchema = z.object({
  id: z.string(),
  player_id: z.string(),
  source: z.enum(["demo", "riot"]),
  title: z.string(),
  filters: diagnosisReportSchema.shape.filters,
  created_at: z.string(),
  updated_at: z.string(),
});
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
