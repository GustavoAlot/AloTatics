import { z } from "zod";

export const metaReferenceNoticeSchema = z.object({
  game_count: z.number().int().positive(),
  board_count: z.number().int().min(8),
  set_number: z.number().int().positive(),
  patch: z.string().nullable(),
  updated_at: z.iso.datetime({ offset: true }),
  stale: z.boolean(),
});

export type MetaReferenceNotice = z.infer<typeof metaReferenceNoticeSchema>;
