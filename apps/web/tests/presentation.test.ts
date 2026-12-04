import { expect, test } from "vitest";
import { displayAnalysisText, displayGameName, displayPatch } from "@/shared/presentation";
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

test.each([
  ["14.24", "14.24"],
  ["19.1.0", "19.1"],
  ["15.16b", "15.16b"],
  ["TFT Unreal Version ?.?.?.?", null],
  ["", null],
  [null, null],
])(
  "patch presentation accepts numeric versions and omits unavailable value %s",
  (raw, expected) => {
    expect(displayPatch(raw)).toBe(expected);
  },
);

test("unavailable patch prose is readable without changing the reported statistics", () => {
  expect(displayAnalysisText("TFT Unreal Version ?.?.?.?: 4 de 8 (50%).")).toBe(
    "versão não informada: 4 de 8 (50%).",
  );
});

test.each(["name", "#BR1", "name#", "a#b#c", "a\u0000#BR1"])("rejects invalid ID %s", (value) => {
  expect(parseRiotId(value)).toBeNull();
});
