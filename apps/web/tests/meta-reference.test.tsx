import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";
import { ReferenceNotice } from "@/features/meta/reference-notice";
import { metaReferenceNoticeSchema } from "@/features/meta/contracts";

afterEach(cleanup);

const sample = {
  game_count: 487,
  board_count: 3896,
  set_number: 19,
  patch: null,
  updated_at: "2026-12-07T20:00:00Z",
  stale: false,
};

test("reference notice discloses the actual sample and missing patch", () => {
  render(<ReferenceNotice reference={metaReferenceNoticeSchema.parse(sample)} />);
  expect(screen.getByLabelText("Referência estatística usada").textContent).toContain(
    "487 partidas de alto elo BR",
  );
  expect(screen.getByText(/Patch não informado pela Riot/)).toBeTruthy();
});

test("historical answers without a reference show no invented source", () => {
  const { container } = render(<ReferenceNotice />);
  expect(container.childElementCount).toBe(0);
});

test("reference notice marks stale data and validates the boundary", () => {
  render(<ReferenceNotice reference={{ ...sample, patch: "19.1", stale: true }} />);
  expect(screen.getByText(/Os dados podem estar desatualizados/)).toBeTruthy();
  expect(metaReferenceNoticeSchema.safeParse({ ...sample, game_count: -1 }).success).toBe(false);
});
