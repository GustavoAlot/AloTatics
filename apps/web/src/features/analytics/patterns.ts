import { z } from "zod";
import { metricsSchema, type Filters } from "@/features/analytics/contracts";
import { request } from "@/shared/http";

export const patternReportSchema = z.object({
  population: z.enum(["profile", "collected_lobbies"]),
  source: z.enum(["demo", "riot"]),
  view: z.enum(["unit_builds", "formations", "levels"]),
  game_count: z.number().int().nonnegative(),
  board_count: z.number().int().nonnegative(),
  reference_hash: z.string(),
  groups: z.array(
    z.object({
      key: z.string(),
      set_number: z.number().int(),
      patch: z.string(),
      patch_known: z.boolean(),
      queue_id: z.number().int(),
      character_id: z.string().nullable(),
      stars: z.number().int().nullable(),
      item_names: z.array(z.string()),
      item_ids: z.array(z.number().int()),
      roster: z.array(z.string()),
      active_traits: z.array(z.string()),
      level: z.number().int().nullable(),
      metrics: metricsSchema,
      observation_count: z.number().int().nonnegative(),
      small_sample: z.boolean(),
      reference: z
        .object({
          name: z.string(),
          cost: z.number().int().nullable(),
          required_player_level: z.number().int().nullable(),
          requires_post_combat_unlock: z.boolean().nullable(),
          field_in_combat: z.boolean().nullable(),
          unlock_conditions: z.array(z.string()),
          source_urls: z.array(z.string().url()),
          source_version: z.string(),
        })
        .nullable(),
    }),
  ),
  omitted_groups: z.number().int().nonnegative(),
  final_fields: z.array(
    z.object({
      field: z.enum(["gold_left", "last_round", "players_eliminated", "damage_to_players"]),
      observed_count: z.number().int().nonnegative(),
      missing_count: z.number().int().nonnegative(),
      average: z.number().nullable(),
    }),
  ),
  limitations: z.array(z.string()),
});
export type PatternReport = z.infer<typeof patternReportSchema>;
export const rankHistorySchema = z.array(
  z.object({
    observed_at: z.string().datetime(),
    label: z.string(),
    tier: z.string().nullable(),
    division: z.string().nullable(),
    league_points: z.number().int().nonnegative().nullable(),
  }),
);

export function fetchPatterns(
  id: string,
  filters: Filters,
  population: PatternReport["population"],
  view: PatternReport["view"],
  signal?: AbortSignal,
) {
  const params = new URLSearchParams({
    limit: String(filters.limit),
    queue_id: String(filters.queue),
    population,
    view,
  });
  if (filters.patch) params.set("patch", filters.patch);
  if (filters.set) params.set("set_number", filters.set);
  return request(`/api/players/${encodeURIComponent(id)}/patterns?${params}`, patternReportSchema, {
    signal,
  });
}
