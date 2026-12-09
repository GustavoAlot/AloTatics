import { beforeEach, expect, test, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { PlayerControls } from "@/features/players/player-controls";
import { usePlayer } from "@/features/players/player-provider";

const navigation = vi.hoisted(() => ({ push: vi.fn() }));
vi.mock("next/navigation", () => ({
  usePathname: () => "/overview",
  useRouter: () => navigation,
}));
vi.mock("@/features/players/player-provider", () => ({ usePlayer: vi.fn() }));

const demo = {
  id: "demo-luna",
  game_name: "Luna",
  tag_line: "DEMO",
  region: "BR1" as const,
  source: "demo" as const,
  rank: null,
};
const real = {
  ...demo,
  id: "saved-player",
  game_name: "Jogador",
  tag_line: "BR1",
  source: "riot" as const,
};

function state(
  overrides: Partial<ReturnType<typeof usePlayer>> = {},
): ReturnType<typeof usePlayer> {
  return {
    configuration: {
      phase: 5,
      mode: "local",
      data_provider: "demo",
      riot_enabled: true,
      default_region: "BR1",
      max_matches_per_sync: 50,
      demo_players: [demo],
      published_players: [],
      portfolio: null,
      ai: {
        enabled: false,
        reason: "disabled",
        provider: "gemini",
        model: null,
        max_calls_per_24h: 10,
      },
      coach: { max_model_calls: 3, max_tool_calls: 4, max_history_turns: 4, max_turns: 30 },
    },
    selected: demo,
    saved: [demo, real],
    dashboard: null,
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
    ...overrides,
  };
}

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(usePlayer).mockReturnValue(state());
});

test("one dropdown offers demo and saved profiles without duplicating the demo", () => {
  render(<PlayerControls />);
  expect(screen.getAllByRole("combobox")).toHaveLength(1);
  fireEvent.focus(screen.getByRole("combobox"));
  expect(screen.getAllByRole("option")).toHaveLength(2);
  expect(screen.getByRole("button", { name: /Luna.*DEMO.*Demo/i })).toBeTruthy();
  expect(screen.getByRole("button", { name: /Jogador.*BR1.*Recente/i })).toBeTruthy();
});

test("selecting a saved profile does not make a new Riot synchronization", () => {
  const context = state();
  vi.mocked(usePlayer).mockReturnValue(context);
  render(<PlayerControls />);
  fireEvent.focus(screen.getByRole("combobox"));
  fireEvent.click(screen.getByRole("button", { name: /Jogador.*BR1.*Recente/i }));
  expect(context.select).toHaveBeenCalledWith(real);
  expect(context.synchronize).not.toHaveBeenCalled();
});

test("new Riot ID is trimmed and searched only on explicit submission", () => {
  const context = state();
  vi.mocked(usePlayer).mockReturnValue(context);
  render(<PlayerControls />);
  fireEvent.change(screen.getByRole("combobox"), { target: { value: " Novo Nome # BR1 " } });
  expect(context.synchronize).not.toHaveBeenCalled();
  fireEvent.submit(screen.getByRole("search"));
  expect(context.synchronize).toHaveBeenCalledExactlyOnceWith({
    provider: "riot",
    game_name: "Novo Nome",
    tag_line: "BR1",
    region: "BR1",
    limit: 20,
  });
});

test("incomplete Riot ID gives an actionable hint without making a request", () => {
  const context = state();
  vi.mocked(usePlayer).mockReturnValue(context);
  render(<PlayerControls />);
  fireEvent.change(screen.getByRole("combobox"), { target: { value: "Sem tag" } });
  fireEvent.submit(screen.getByRole("search"));
  expect(screen.getByRole("status").textContent).toContain("Nome#Tag");
  expect(context.synchronize).not.toHaveBeenCalled();
});

test("arrow keys select a saved profile and Escape closes the menu", () => {
  const context = state();
  vi.mocked(usePlayer).mockReturnValue(context);
  render(<PlayerControls />);
  const input = screen.getByRole("combobox");
  fireEvent.keyDown(input, { key: "ArrowDown" });
  fireEvent.keyDown(input, { key: "ArrowDown" });
  fireEvent.keyDown(input, { key: "Enter" });
  expect(context.select).toHaveBeenCalledWith(real);
  fireEvent.focus(input);
  expect(screen.getByRole("listbox")).toBeTruthy();
  fireEvent.keyDown(input, { key: "Escape" });
  expect(screen.queryByRole("listbox")).toBeNull();
});

test("profile controls are unavailable while generation owns the scope", () => {
  vi.mocked(usePlayer).mockReturnValue(state({ profileLocked: true }));
  render(<PlayerControls />);
  expect((screen.getByRole("combobox") as HTMLInputElement).disabled).toBe(true);
  expect(
    screen.getAllByRole("button").every((button) => (button as HTMLButtonElement).disabled),
  ).toBe(true);
});

test("public demo never submits a new real-player lookup", () => {
  const context = state();
  context.configuration = { ...context.configuration!, mode: "public_demo", riot_enabled: false };
  vi.mocked(usePlayer).mockReturnValue(context);
  render(<PlayerControls />);
  fireEvent.change(screen.getByRole("combobox"), { target: { value: "Novo#BR1" } });
  fireEvent.submit(screen.getByRole("search"));
  expect(context.synchronize).not.toHaveBeenCalled();
  expect(screen.getByRole("status").textContent).toContain("perfis disponíveis");
});
