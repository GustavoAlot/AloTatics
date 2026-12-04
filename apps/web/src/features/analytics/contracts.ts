import { z } from "zod";
import { playerSchema, matchSchema } from "@/features/players/contracts";
export const metricsSchema = z.object({
  match_count: z.number().int().min(0),
  average_placement: z.number().nullable(),
  top_four_rate: z.number().min(0).max(100).nullable(),
  win_rate: z.number().min(0).max(100).nullable(),
});
export const groupSchema = metricsSchema.extend({ key: z.string(), label: z.string() });
export const frequencySchema = z.array(
  z.object({ name: z.string(), count: z.number().int().min(0) }),
);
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
export type Dashboard = z.infer<typeof dashboardSchema>;
export type Filters = { limit: 10 | 20 | 50; patch: string; set: string; queue: 1090 | 1100 };
