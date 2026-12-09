import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { CoachView } from "@/features/coach/coach-view";
import type { Player } from "@/features/players/contracts";
import { ApiError } from "@/shared/http";

const api = vi.hoisted(() => ({
  fetchConversations: vi.fn(),
  fetchConversation: vi.fn(),
  createConversation: vi.fn(),
  sendCoachMessage: vi.fn(),
}));
const profile = vi.hoisted(() => ({ selected: null as Player | null }));
vi.mock("@/features/coach/api", () => api);
vi.mock("@/features/players/player-provider", () => ({
  usePlayer: () => ({
    selected: profile.selected,
    busy: false,
    filters: {},
    configuration: { mode: "local", ai: { enabled: true }, coach: { max_turns: 30 } },
    setProfileLocked: () => {},
  }),
}));
vi.mock("@/features/analytics/filter-bar", () => ({ FilterBar: () => null }));
vi.mock("@/shared/components/site-footer", () => ({ SiteFooter: () => null }));

const luna: Player = {
  id: "demo-luna",
  game_name: "Luna",
  tag_line: "DEMO",
  region: "BR1",
  source: "demo",
  rank: null,
};
const pizza: Player = {
  id: "player-pizza",
  game_name: "guspizza",
  tag_line: "br1",
  region: "BR1",
  source: "riot",
  rank: null,
};
const conversation = {
  id: "conversation",
  player_id: luna.id,
  source: "demo",
  title: "Revisão",
  created_at: "2026-12-05T12:00:00Z",
  filters: { limit: 20, set_number: 13, patch: null, queue_id: 1100 },
};
const question = "Como está meu desempenho nesta amostra?";
const failed = {
  id: "failed-turn",
  request_id: "failed-request",
  message: question,
  status: "failed",
  answer: null,
  error_code: "ai_cooldown",
  error_message: "Aguarde o intervalo entre solicitações de IA.",
  retry_at: "2026-12-05T12:00:02Z",
};
const success = {
  ...failed,
  id: "success-turn",
  status: "success",
  retry_at: null,
  answer: {
    answer: "A amostra foi consultada.",
    evidence_status: "grounded",
    suggested_exercise: "",
  },
};

beforeEach(() => {
  vi.useFakeTimers();
  vi.setSystemTime(new Date("2026-12-05T12:00:00Z"));
  vi.clearAllMocks();
  profile.selected = luna;
  Object.defineProperty(HTMLElement.prototype, "scrollIntoView", {
    value: vi.fn(),
    configurable: true,
  });
  api.fetchConversations.mockResolvedValue([conversation]);
  api.fetchConversation.mockResolvedValue({ conversation, turns: [] });
  api.sendCoachMessage.mockResolvedValue(success);
});
afterEach(() => vi.useRealTimers());

test("the response shows the server's five-game window and its actual metrics", async () => {
  api.fetchConversation.mockResolvedValue({
    conversation,
    turns: [
      {
        ...success,
        answer: {
          ...success.answer,
          match_window: {
            requested_count: 5,
            analyzed_count: 5,
            complete: true,
            metrics: { match_count: 5, average_placement: 4, top_four_rate: 60, win_rate: 20 },
            placements: [1, 5, 2, 8, 4],
            levels: [9, 9, 9, 9, 8],
          },
          match_observations: [1, 2, 3, 4, 5].map((recent_index) => ({
            recent_index,
            observation: `Observação da partida ${recent_index}.`,
          })),
        },
      },
    ],
  });
  await openCoach();
  const recap = screen.getByLabelText("Recorte da análise");
  expect(screen.getByText("A amostra foi consultada.").compareDocumentPosition(recap) & 4).toBe(4);
  expect(recap.textContent).toContain("5 de 5 partidas solicitadas");
  expect(recap.textContent).toContain("Colocação média: 4");
  expect(recap.textContent).toContain("60%");
  expect(recap.textContent).toContain("20%");
  expect(recap.textContent).toContain("1º → 5º → 2º → 8º → 4º");
  expect(screen.getAllByText(/^Partida \d$/)).toHaveLength(5);
  expect(api.sendCoachMessage).not.toHaveBeenCalled();
});

test("a conversational reply does not invent a per-game report or a small-sample explanation", async () => {
  api.fetchConversation.mockResolvedValue({
    conversation,
    turns: [
      {
        ...success,
        answer: {
          ...success.answer,
          answer: "Falta uma referência do meta desse patch para confirmar essa comparação.",
          evidence_status: "insufficient",
          match_window: null,
          match_observations: [],
        },
      },
    ],
  });
  await openCoach();
  expect(screen.getByText(/Falta uma referência do meta/)).toBeTruthy();
  expect(screen.queryByLabelText("Recorte da análise")).toBeNull();
  expect(screen.queryByText(/Há poucos dados/)).toBeNull();
  expect(api.sendCoachMessage).not.toHaveBeenCalled();
});

test("a partial empty window stays explicit and does not display invented percentages", async () => {
  api.fetchConversation.mockResolvedValue({
    conversation,
    turns: [
      {
        ...success,
        answer: {
          ...success.answer,
          evidence_status: "insufficient",
          match_window: {
            requested_count: 5,
            analyzed_count: 0,
            complete: false,
            metrics: {
              match_count: 0,
              average_placement: null,
              top_four_rate: null,
              win_rate: null,
            },
            placements: [],
            levels: [],
          },
        },
      },
    ],
  });
  await openCoach();
  const recap = screen.getByLabelText("Recorte da análise");
  expect(recap.textContent).toContain("0 de 5 partidas solicitadas");
  expect(recap.textContent).toContain("Recorte parcial");
  expect(recap.textContent).not.toContain("0%");
});

async function openCoach() {
  let view!: ReturnType<typeof render>;
  await act(async () => {
    view = render(<CoachView />);
  });
  return view;
}
async function askQuestion() {
  fireEvent.change(screen.getByRole("textbox"), { target: { value: question } });
  await act(async () => {
    fireEvent.click(screen.getByRole("button", { name: "Enviar pergunta" }));
  });
}
function sendButton() {
  return screen.getByRole("button", { name: "Enviar pergunta" }) as HTMLButtonElement;
}

test("switching players opens their own conversations, clears the draft and scopes sends", async () => {
  const other = { ...conversation, id: "pizza-conversation", player_id: pizza.id, source: "riot" };
  const firstAnswer = { ...success, answer: { ...success.answer, answer: "Análise da Luna." } };
  api.fetchConversations.mockImplementation(async (playerId) =>
    playerId === luna.id ? [conversation] : [other],
  );
  api.fetchConversation.mockImplementation(async (playerId) => ({
    conversation: playerId === luna.id ? conversation : other,
    turns: playerId === luna.id ? [firstAnswer] : [],
  }));
  const view = await openCoach();
  expect(screen.getByRole("group", { name: "Jogador desta conversa" }).textContent).toContain(
    "Luna#DEMO",
  );
  expect(screen.getByText("Análise da Luna.")).toBeTruthy();
  fireEvent.change(screen.getByRole("textbox"), { target: { value: "Rascunho da Luna" } });

  profile.selected = pizza;
  await act(async () => view.rerender(<CoachView />));
  expect(screen.getByRole("group", { name: "Jogador desta conversa" }).textContent).toContain(
    "guspizza#br1",
  );
  expect(screen.getByText("HISTÓRICO RIOT")).toBeTruthy();
  expect(screen.queryByText("Análise da Luna.")).toBeNull();
  expect((screen.getByRole("textbox") as HTMLTextAreaElement).value).toBe("");
  await askQuestion();
  expect(api.sendCoachMessage).toHaveBeenCalledWith(pizza.id, other.id, {
    request_id: expect.any(String),
    message: question,
  });

  profile.selected = luna;
  await act(async () => view.rerender(<CoachView />));
  expect(screen.getByText("Análise da Luna.")).toBeTruthy();
  expect(screen.queryByText("A amostra foi consultada.")).toBeNull();
  expect(screen.getByText("Luna#DEMO")).toBeTruthy();
});

test("a late conversation load cannot appear under another player's name", async () => {
  const detail = { conversation, turns: [success] };
  let finishLoad!: (result: typeof detail) => void;
  api.fetchConversation.mockReturnValueOnce(
    new Promise<typeof detail>((resolve) => {
      finishLoad = resolve;
    }),
  );
  const view = await openCoach();
  const oldSignal = api.fetchConversation.mock.calls[0][2] as AbortSignal;
  api.fetchConversations.mockResolvedValue([]);
  profile.selected = pizza;
  await act(async () => view.rerender(<CoachView />));
  await act(async () => finishLoad(detail));

  expect(oldSignal.aborted).toBe(true);
  expect(screen.getByText("guspizza#br1")).toBeTruthy();
  expect(screen.queryByText("A amostra foi consultada.")).toBeNull();
  expect((screen.getByRole("textbox") as HTMLTextAreaElement).disabled).toBe(true);
  expect(api.sendCoachMessage).not.toHaveBeenCalled();
});

test("a late answer stays out of the newly selected player's conversation", async () => {
  let finishSend!: (turn: typeof success) => void;
  api.sendCoachMessage.mockReturnValueOnce(
    new Promise<typeof success>((resolve) => {
      finishSend = resolve;
    }),
  );
  const view = await openCoach();
  await askQuestion();
  const other = { ...conversation, id: "pizza-conversation", player_id: pizza.id, source: "riot" };
  api.fetchConversations.mockResolvedValue([other]);
  api.fetchConversation.mockResolvedValue({ conversation: other, turns: [] });
  // A navigation/remount can replace the session even while the profile selector is locked.
  profile.selected = pizza;
  await act(async () => view.rerender(<CoachView />));
  await act(async () => finishSend(success));

  expect(api.sendCoachMessage.mock.calls[0].slice(0, 2)).toEqual([luna.id, conversation.id]);
  expect(screen.getByText("guspizza#br1")).toBeTruthy();
  expect(screen.queryByText("A amostra foi consultada.")).toBeNull();
  expect(screen.queryByRole("article")).toBeNull();
  expect((screen.getByRole("textbox") as HTMLTextAreaElement).value).toBe("");
});

test("a saved cooldown counts down, keeps the question, and never resends automatically", async () => {
  api.sendCoachMessage.mockResolvedValueOnce(failed);
  await openCoach();
  await askQuestion();
  expect(screen.getByRole("textbox").getAttribute("disabled")).toBeNull();
  expect((screen.getByRole("textbox") as HTMLTextAreaElement).value).toBe(question);
  expect(screen.getByRole("status").textContent).toContain("Aguarde 2 segundos");
  expect(sendButton().disabled).toBe(true);
  act(() => vi.advanceTimersByTime(2000));
  expect(sendButton().disabled).toBe(false);
  expect(api.sendCoachMessage).toHaveBeenCalledTimes(1);
  await act(async () => fireEvent.click(sendButton()));
  expect(api.sendCoachMessage).toHaveBeenCalledTimes(2);
  expect(api.sendCoachMessage.mock.calls[0][2].request_id).not.toBe(
    api.sendCoachMessage.mock.calls[1][2].request_id,
  );
});

test("reloading a conversation retains the original cooldown deadline", async () => {
  api.fetchConversation.mockResolvedValue({ conversation, turns: [failed] });
  vi.setSystemTime(new Date("2026-12-05T12:00:01Z"));
  await openCoach();
  fireEvent.change(screen.getByRole("textbox"), { target: { value: question } });
  expect(screen.getByRole("status").textContent).toContain("Aguarde 1 segundo");
  expect(sendButton().disabled).toBe(true);
  act(() => vi.advanceTimersByTime(1000));
  expect(sendButton().disabled).toBe(false);
  expect(api.sendCoachMessage).not.toHaveBeenCalled();
});

test("an unknown HTTP outcome verifies the same UUID only after Retry-After", async () => {
  api.sendCoachMessage.mockRejectedValueOnce(new ApiError("Aguarde.", "ai_busy", 2));
  await openCoach();
  await askQuestion();
  const verify = screen.getByRole("button", { name: "Verificar envio" }) as HTMLButtonElement;
  expect(verify.disabled).toBe(true);
  act(() => vi.advanceTimersByTime(2000));
  expect(verify.disabled).toBe(false);
  expect(api.sendCoachMessage).toHaveBeenCalledTimes(1);
  await act(async () => fireEvent.click(verify));
  expect(api.sendCoachMessage).toHaveBeenCalledTimes(2);
  expect(api.sendCoachMessage.mock.calls[0][2]).toEqual(api.sendCoachMessage.mock.calls[1][2]);
});
