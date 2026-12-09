import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { PlayerProvider } from "@/features/players/player-provider";
import { PlayerControls } from "@/features/players/player-controls";
import { CoachView } from "@/features/coach/coach-view";
import { DiagnosisView } from "@/features/diagnostics/diagnosis-view";
import { PortfolioStatistics } from "@/features/demo/portfolio-statistics";
import { configurationSchema } from "@/features/players/contracts";

const api = vi.hoisted(() => ({
  fetchConfiguration: vi.fn(),
  fetchPlayers: vi.fn(),
  syncPlayer: vi.fn(),
  fetchDashboard: vi.fn(),
  request: vi.fn(),
}));
vi.mock("@/features/players/api", () => api);
vi.mock("@/features/analytics/api", () => api);
vi.mock("@/shared/http", async (original) => ({
  ...(await original<typeof import("@/shared/http")>()),
  request: api.request,
}));
vi.mock("next/navigation", () => ({
  usePathname: () => "/overview",
  useRouter: () => ({ push: vi.fn() }),
}));
vi.mock("@/shared/components/site-footer", () => ({ SiteFooter: () => null }));

const player = {
  id: "portfolio-player",
  game_name: "Recorded Owner",
  tag_line: "BR1",
  region: "BR1",
  source: "riot",
  rank: null,
};
const reference = {
  game_count: 556,
  board_count: 4448,
  set_number: 19,
  patch: null,
  updated_at: "2026-12-08T17:38:00Z",
  stale: true,
};
const configuration = configurationSchema.parse({
  phase: 5,
  mode: "public_demo",
  data_provider: "demo",
  riot_enabled: false,
  default_region: "BR1",
  max_matches_per_sync: 50,
  demo_players: [],
  published_players: [player],
  portfolio: { exported_at: "2026-12-09T12:00:00Z", history_count: 69, reference },
  ai: {
    enabled: false,
    reason: "private_only",
    provider: "gemini",
    model: null,
    max_calls_per_24h: 0,
  },
  coach: { max_model_calls: 0, max_tool_calls: 0, max_history_turns: 0, max_turns: 0 },
});
afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});
const examples = [1, 2].map((index) => ({
  id: `example-${index}`,
  title: `Exemplo ${index}`,
  filters: { limit: 20, set_number: 19 },
  turns: [
    {
      created_at: "2026-12-08T12:00:00Z",
      question: `Pergunta original ${index}`,
      answer: `Resposta original ${index}`,
      suggested_exercise: "",
      meta_reference: reference,
    },
  ],
}));
beforeEach(() => {
  vi.clearAllMocks();
  localStorage.clear();
  api.fetchConfiguration.mockResolvedValue(configuration);
  api.fetchPlayers.mockResolvedValue([]);
  api.fetchDashboard.mockResolvedValue({ player, metrics: { match_count: 20 }, matches: [] });
});
async function open(children: React.ReactNode) {
  await act(async () => {
    render(<PlayerProvider>{children}</PlayerProvider>);
  });
}

test("public bootstrap opens the recorded profile without syncing or offering refresh", async () => {
  await open(<PlayerControls />);
  expect(screen.getByText("Recorded Owner")).toBeTruthy();
  expect(api.syncPlayer).not.toHaveBeenCalled();
  expect(api.fetchPlayers.mock.calls.map((call) => call[0])).toEqual(["demo"]);
  expect(
    screen.queryByRole("button", { name: "Atualizar partidas do perfil selecionado" }),
  ).toBeNull();
});

test("hosted bootstrap waits for the public API before loading the recorded profile", async () => {
  vi.stubEnv("NEXT_PUBLIC_PORTFOLIO_MODE", "true");
  const health = vi.fn().mockResolvedValue(
    new Response(JSON.stringify({ status: "ready", schema: "portfolio-v1" }), {
      headers: { "Content-Type": "application/json" },
    }),
  );
  vi.stubGlobal("fetch", health);
  await open(<PlayerControls />);
  expect(health.mock.calls[0][0]).toMatch(/\/health\/ready$/);
  expect(screen.getByText("Recorded Owner")).toBeTruthy();
  expect(api.syncPlayer).not.toHaveBeenCalled();
});

test("a hosted build rejects private configuration before querying any player", async () => {
  vi.stubEnv("NEXT_PUBLIC_PORTFOLIO_MODE", "true");
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ status: "ready", schema: "portfolio-v1" }), {
        headers: { "Content-Type": "application/json" },
      }),
    ),
  );
  api.fetchConfiguration.mockResolvedValue({ ...configuration, mode: "local", riot_enabled: true });
  await open(<PlayerControls />);
  expect(screen.getByRole("alert").textContent).toContain("não corresponde à demonstração pública");
  expect(api.fetchPlayers).not.toHaveBeenCalled();
  expect(api.fetchDashboard).not.toHaveBeenCalled();
});

test("Coach switches between real recorded excerpts without a live composer", async () => {
  api.request.mockResolvedValue(examples);
  await open(<CoachView />);
  expect(screen.getByText("Resposta original 1")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: /Exemplo 2/ }));
  expect(screen.getByText("Resposta original 2")).toBeTruthy();
  expect(screen.queryByText("Resposta original 1")).toBeNull();
  expect(screen.queryByRole("textbox")).toBeNull();
  expect(screen.queryByRole("button", { name: "Enviar pergunta" })).toBeNull();
  expect(screen.getByLabelText("Sobre esta demonstração").textContent).toContain(
    "não gera respostas novas",
  );
  expect(api.request.mock.calls.every((call) => call[0] === "/api/portfolio/conversations")).toBe(
    true,
  );
});

test("Insights retains the saved report date and never requests the private diagnosis route", async () => {
  api.request.mockResolvedValue({
    created_at: "2026-12-05T15:52:00Z",
    source: "riot",
    sample_size: 30,
    filters: { limit: 50, set_number: 19 },
    meta_reference: null,
    diagnosis: {
      summary: "Resumo original preservado.",
      strengths: [],
      weaknesses: [],
      observations: [],
      hypotheses: [],
      recommendations: [{ title: "Revisar", action: "Observe o quadro final." }],
      limitations: [],
    },
  });
  await open(<DiagnosisView />);
  expect(screen.getByText("Resumo original preservado.")).toBeTruthy();
  expect(screen.getByText(/Gerado em 05\/12\/2026/)).toBeTruthy();
  expect(screen.queryByRole("button", { name: /Gerar|Analisar/ })).toBeNull();
  expect(api.request.mock.calls.every((call) => call[0] === "/api/portfolio/insight")).toBe(true);
});

test("statistics filter queries the saved reference only after applying the champion", async () => {
  api.request.mockResolvedValue({
    status: "ok",
    limitations: [],
    groups: [
      {
        label: "Ahri",
        item_labels: [],
        outcome: { board_count: 40, average_placement: 4, top_four_rate: 60, win_rate: 10 },
      },
    ],
  });
  await open(<PortfolioStatistics />);
  expect(screen.getByText("Ahri")).toBeTruthy();
  const before = api.request.mock.calls.length;
  fireEvent.change(screen.getByLabelText("Campeão"), { target: { value: "Ahri" } });
  expect(api.request).toHaveBeenCalledTimes(before);
  await act(async () => {
    fireEvent.click(screen.getByRole("button", { name: "Filtrar" }));
  });
  const path = api.request.mock.calls.at(-1)?.[0] as string;
  expect(new URL(path, "http://localhost").searchParams.get("character_id")).toBe("Ahri");
  expect(api.request.mock.calls.every((call) => call[0].startsWith("/api/portfolio/meta?"))).toBe(
    true,
  );
});
