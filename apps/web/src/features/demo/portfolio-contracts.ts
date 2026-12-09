import { z } from "zod";
import { metaReferenceNoticeSchema } from "@/features/meta/contracts";

const finding = z.object({ title: z.string(), description: z.string() });
export const publishedInsightSchema = z.object({
  created_at: z.string(),
  source: z.literal("riot"),
  sample_size: z.number().int().positive(),
  filters: z.object({
    limit: z.number().int(),
    set_number: z.number().nullable(),
    patch: z.string().nullable(),
    queue_id: z.number().int(),
  }),
  diagnosis: z.object({
    summary: z.string(),
    strengths: z.array(finding),
    weaknesses: z.array(finding),
    observations: z.array(finding),
    hypotheses: z.array(finding),
    recommendations: z.array(z.object({ title: z.string(), action: z.string() })),
    limitations: z.array(z.string()),
  }),
  meta_reference: metaReferenceNoticeSchema.nullable(),
});
export const publishedConversationsSchema = z.array(
  z.object({
    id: z.string(),
    title: z.string(),
    filters: z.object({ limit: z.number(), set_number: z.number().nullable() }),
    turns: z.array(
      z.object({
        created_at: z.string(),
        question: z.string(),
        answer: z.string(),
        suggested_exercise: z.string(),
        meta_reference: metaReferenceNoticeSchema.nullable(),
      }),
    ),
  }),
);
export const publicMetaReportSchema = z.object({
  status: z.enum(["ok", "no_evidence", "unavailable"]),
  groups: z.array(
    z.object({
      label: z.string(),
      character_id: z.string().nullable(),
      item_names: z.array(z.string()),
      item_labels: z.array(z.string()),
      units: z.array(z.string()),
      outcome: z.object({
        board_count: z.number().int(),
        average_placement: z.number(),
        top_four_rate: z.number(),
        win_rate: z.number(),
        presence_rate: z.number(),
      }),
    }),
  ),
  limitations: z.array(z.string()),
});
export type PublishedInsight = z.infer<typeof publishedInsightSchema>;
export type PublishedConversations = z.infer<typeof publishedConversationsSchema>;
export type PublicMetaReport = z.infer<typeof publicMetaReportSchema>;
