import { z } from "zod";
import { coachTurnSchema } from "@/features/coach/contracts";
import { knowledgeHitSchema } from "@/features/knowledge/contracts";
import { executionSchema } from "@/shared/contracts/generation";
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
