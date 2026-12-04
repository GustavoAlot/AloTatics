import { beforeEach, expect, test, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MatchTable, PerformanceView } from "@/features/analytics/performance-view";
import { MatchDetail } from "@/features/players/match-detail";
import { usePlayer } from "@/features/players/player-provider";
import { fetchDashboard } from "@/features/analytics/api";
import { fetchMatch } from "@/features/players/api";
import { dashboardSchema } from "@/features/analytics/contracts";

vi.mock("@/features/players/player-provider", () => ({ usePlayer: vi.fn() }));
vi.mock("@/features/analytics/api", () => ({ fetchDashboard: vi.fn() }));
vi.mock("@/features/players/api", () => ({ fetchMatch: vi.fn() }));

const player = {
  id: "demo-test",
  game_name: "Demo",
  tag_line: "DEMO",
  region: "BR1",
  source: "demo",
  rank: null,
};
const metrics = { match_count: 1, average_placement: 3, top_four_rate: 100, win_rate: 0 };
const match = {
  id: "DEMO_1",
  played_at: "2024-12-12T18:00:00Z",
  patch: "14.24",
  game_version: "Version 14.24.1 (demo)",
  set_number: 13,
  queue_id: 1100,
  game_type: "standard",
  placement: 3,
  level: 8,
  duration_seconds: 1800,
  survival_seconds: null,
  units: Array.from({ length: 6 }, () => ({
    character_id: "TFT13_Akali",
    tier: 2,
    rarity: null,
    item_names: ["TFT_Item_JeweledGauntlet"],
    item_ids: [],
  })),
  traits: [{ name: "TFT13_Conqueror", num_units: 6, tier_current: 2, style: 2 }],
};
const dashboard = dashboardSchema.parse({
  player,
  metrics,
  matches: [match],
  distribution: [0, 0, 1, 0, 0, 0, 0, 0],
  compositions: [{ ...metrics, key: "13:14.24:1100:TFT13_Conqueror", label: "TFT13_Conqueror" }],
  patches: [{ ...metrics, key: "14.24", label: "14.24" }],
  traits: [{ name: "TFT13_Conqueror", count: 1 }],
  units: [{ name: "TFT13_Akali", count: 1 }],
  items: [{ name: "TFT_Item_JeweledGauntlet", count: 1 }],
  comparison: {
    recent: metrics,
    previous: { match_count: 0, average_placement: null, top_four_rate: null, win_rate: null },
    average_placement_delta: null,
    top_four_rate_delta: null,
  },
  available_patches: ["14.24"],
  available_sets: [13],
  stored_matches: 1,
  excluded_matches: 0,
  synced_at: "2024-12-12T18:00:00Z",
  limitations: [],
});

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(fetchDashboard).mockResolvedValue(dashboard);
  vi.mocked(fetchMatch).mockResolvedValue(dashboard.matches[0]);
  vi.mocked(usePlayer).mockReturnValue({
    configuration: null,
    dashboard,
    selected: dashboard.player,
    saved: [dashboard.player],
    filters: { limit: 20, patch: "", set: "", queue: 1100 },
    busy: false,
    profileLocked: false,
    setProfileLocked: vi.fn(),
    error: null,
    note: "",
    select: vi.fn(),
    synchronize: vi.fn(),
    changeFilters: vi.fn(),
    retry: vi.fn(),
  });
});

test("history renders every final-board portrait and preserves the match-details link", async () => {
  const { container } = render(
    <MatchTable matches={dashboard.matches} playerId={dashboard.player.id} demo />,
  );
  await waitFor(() => expect(container.querySelectorAll(".champion-lineup img")).toHaveLength(6));
  expect(screen.getAllByRole("img", { name: "Akali · 2 estrelas" })).toHaveLength(6);
  expect(screen.getByText("Conquistador")).toBeTruthy();
  expect(screen.getByRole("link", { name: "Ver partida" }).getAttribute("href")).toBe(
    "/matches/demo-test/DEMO_1",
  );
});

test("match details resolve champion, item and trait images from the match scope", async () => {
  const { container } = render(<MatchDetail playerId="demo-test" matchId="DEMO_1" />);
  await waitFor(() =>
    expect(container.querySelectorAll(".unit-card .game-asset-image-champion")).toHaveLength(6),
  );
  expect(container.querySelectorAll(".unit-card .game-asset-image-item")).toHaveLength(6);
  expect(container.querySelectorAll(".detail-traits .game-asset-image-trait")).toHaveLength(1);
  expect(screen.getByText(/Partida simulada/)).toBeTruthy();
});

test("overview adds category icons while retaining metrics and filtered history", async () => {
  const { container } = render(<PerformanceView />);
  await waitFor(() => expect(container.querySelectorAll(".frequency-list img")).toHaveLength(3));
  expect(container.querySelector(".group-table .game-asset-image-trait")).not.toBeNull();
  expect(screen.getByText("Taxa de Top 4")).toBeTruthy();
  expect(container.querySelectorAll(".champion-lineup img")).toHaveLength(6);
  expect(fetchDashboard).not.toHaveBeenCalled();
  expect(fetchMatch).not.toHaveBeenCalled();
});
