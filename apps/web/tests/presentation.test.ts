import { expect, test } from "vitest";
import { displayAnalysisText, displayGameName } from "@/shared/presentation";
import { parseRiotId } from "@/features/players/search";

test.each([
  ["DA_18_Vanguard", "Vanguard"],
  ["TFT18_DA_18_Vanguard", "Vanguard"],
  ["TFT_Item_JeweledGauntlet", "Jeweled Gauntlet"],
  ["TFT13_BlackRose", "Black Rose"],
])("display formatting preserves canonical input %s", (raw, expected) => {
  expect(displayGameName(raw)).toBe(expected);
});

test("model prose formatting preserves statistics and removes internal references", () => {
  expect(displayAnalysisText("DA_18_Vanguard: 4 de 8 (50%) [group.0].")).toBe(
    "Vanguard: 4 de 8 (50%).",
  );
});

test.each(["name", "#BR1", "name#", "a#b#c", "a\u0000#BR1"])("rejects invalid ID %s", (value) => {
  expect(parseRiotId(value)).toBeNull();
});
