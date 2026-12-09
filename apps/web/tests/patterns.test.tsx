import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";
import { PatternsView } from "@/features/analytics/patterns-view";
import { patternReportSchema } from "@/features/analytics/patterns";
import { matchSchema } from "@/features/players/contracts";

const state = vi.hoisted(() => ({
  mode: "local",
  fetch: vi.fn(),
  request: vi.fn(),
  dashboard: { player: { id: "demo-profile" } },
  filters: { limit: 20, queue: 1100, patch: "", set: "" },
}));
vi.mock("@/features/players/player-provider", () => ({
  usePlayer: () => ({
    dashboard: state.dashboard,
    configuration: { mode: state.mode },
    filters: state.filters,
  }),
}));
vi.mock("@/features/analytics/patterns", async (original) => ({
  ...(await original<typeof import("@/features/analytics/patterns")>()),
  fetchPatterns: state.fetch,
}));
vi.mock("@/shared/http", () => ({ request: state.request }));
vi.mock("@/features/game-assets/game-asset", () => ({
  GameAsset: ({ id }: { id: string }) => <span>{id}</span>,
}));

const report = {
  population: "profile",
  source: "demo",
  view: "unit_builds",
  game_count: 2,
  board_count: 2,
  reference_hash: "recorded-sample-hash",
  omitted_groups: 4,
  final_fields: [],
  limitations: [],
  groups: [
    {
      key: "group",
      set_number: 13,
      patch: "unknown",
      patch_known: false,
      queue_id: 1100,
      character_id: "TFT13_Vladimir",
      stars: 2,
      item_names: ["TFT_Item_One", "TFT_Item_One"],
      item_ids: [],
      roster: [],
      active_traits: [],
      level: null,
      observation_count: 2,
      small_sample: true,
      reference: null,
      metrics: { match_count: 2, average_placement: 4.5, top_four_rate: 50, win_rate: 50 },
    },
  ],
};
beforeEach(() => {
  vi.clearAllMocks();
  state.mode = "local";
  state.fetch.mockResolvedValue(report);
  state.request.mockResolvedValue([]);
});
test("shows actual denominators, duplicate items and limited sample without a meta ranking", async () => {
  render(<PatternsView />);
  expect(await screen.findByText("2 partidas · 2 quadros finais")).toBeTruthy();
  expect(screen.getByText("Amostra pequena")).toBeTruthy();
  expect(screen.getByText("Versão não confirmada")).toBeTruthy();
  expect(screen.getAllByText("TFT_Item_One")).toHaveLength(2);
  expect(screen.getAllByText("50%")).toHaveLength(2);
  expect(screen.getByText(/Mais 4 grupos/)).toBeTruthy();
});
test("switches population and renders the empty corpus without invented opponents", async () => {
  state.fetch.mockImplementation((_id, _filters, population) =>
    Promise.resolve({
      ...report,
      population,
      ...(population === "collected_lobbies" ? { game_count: 0, board_count: 0, groups: [] } : {}),
    }),
  );
  render(<PatternsView />);
  await screen.findByText("2 partidas · 2 quadros finais");
  fireEvent.change(screen.getByLabelText("Amostra"), { target: { value: "collected_lobbies" } });
  await screen.findByText("0 partidas · 0 quadros finais");
  expect(screen.getByText(/Nenhum quadro disponível/)).toBeTruthy();
  await waitFor(() =>
    expect(state.fetch).toHaveBeenLastCalledWith(
      "demo-profile",
      expect.any(Object),
      "collected_lobbies",
      "unit_builds",
      expect.any(AbortSignal),
    ),
  );
});
test("public demo never calls private pattern or ranking endpoints", () => {
  state.mode = "public_demo";
  const { container } = render(<PatternsView />);
  expect(container.innerHTML).toBe("");
  expect(state.fetch).not.toHaveBeenCalled();
  expect(state.request).not.toHaveBeenCalled();
});
test("validates sample rates and preserves old match contracts without new final fields", () => {
  expect(patternReportSchema.safeParse(report).success).toBe(true);
  expect(patternReportSchema.safeParse({ ...report, board_count: -1 }).success).toBe(false);
  const match = {
    id: "saved",
    played_at: "2026-12-07T12:00:00Z",
    patch: "14.24",
    game_version: "14.24.1",
    set_number: 13,
    queue_id: 1100,
    game_type: null,
    placement: 2,
    level: 8,
    duration_seconds: 2100,
    survival_seconds: null,
    units: [],
    traits: [],
  };
  expect(matchSchema.parse(match).final_stats).toBeUndefined();
  const actual = {
    ...match,
    final_stats: {
      gold_left: 0,
      last_round: null,
      players_eliminated: null,
      damage_to_players: null,
    },
  };
  expect(matchSchema.parse(actual).final_stats?.gold_left).toBe(0);
});
