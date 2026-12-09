import { z } from "zod";
import { aiCapabilitySchema } from "@/shared/contracts/generation";
import { metaReferenceNoticeSchema } from "@/features/meta/contracts";
export const playerSchema = z.object({
  id: z.string(),
  game_name: z.string(),
  tag_line: z.string(),
  region: z.literal("BR1"),
  source: z.enum(["demo", "riot"]),
  rank: z.string().nullable(),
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
  final_stats: z
    .object({
      gold_left: z.number().int().nonnegative().nullable(),
      last_round: z.number().int().nonnegative().nullable(),
      players_eliminated: z.number().int().nonnegative().nullable(),
      damage_to_players: z.number().int().nonnegative().nullable(),
    })
    .nullable()
    .optional(),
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
export const configurationSchema = z.object({
  phase: z.literal(5),
  mode: z.enum(["local", "public_demo"]),
  data_provider: z.enum(["demo", "riot"]),
  riot_enabled: z.boolean(),
  default_region: z.literal("BR1"),
  max_matches_per_sync: z.number().int(),
  demo_players: z.array(playerSchema),
  published_players: z.array(playerSchema).default([]),
  portfolio: z
    .object({
      exported_at: z.string(),
      history_count: z.number().int(),
      reference: metaReferenceNoticeSchema,
    })
    .nullish()
    .default(null),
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
export type Player = z.infer<typeof playerSchema>;
export type Match = z.infer<typeof matchSchema>;
export type Configuration = z.infer<typeof configurationSchema>;
export type SyncInput = {
  provider: "demo" | "riot";
  game_name: string;
  tag_line: string;
  region: "BR1";
  limit: 10 | 20 | 50;
};
