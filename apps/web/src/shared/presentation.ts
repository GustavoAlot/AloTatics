const gamePrefix = /^(?:(?:TFT(?:Set)?\d*|DA)(?:_\d+)?_|(?:Trait|Item)_)+/i;

/** Unknown client/build strings remain canonical data, never a player-facing patch label. */
export function displayPatch(value: string | null | undefined): string | null {
  return value?.trim().match(/^(\d{1,3}\.\d{1,3}[a-z]?)(?:\.\d{1,3})?$/i)?.[1] ?? null;
}

/** Display-only formatting: canonical API identifiers remain unchanged in storage. */
export function displayGameName(value: string) {
  return value
    .replace(gamePrefix, "")
    .replace(/([a-z\d])([A-Z])/g, "$1 $2")
    .replace(/([A-Z])([A-Z][a-z])/g, "$1 $2")
    .replace(/_/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

/** Hide internal references in model prose without changing persisted reports. */
export function displayAnalysisText(value: string) {
  return value
    .replace(/\bTFT\s+Unreal\s+Version\s+(?:\?\.)+\?/gi, "versão não informada")
    .replace(/\b(?:TFT(?:Set)?\d*|DA)(?:_\d+)?_[\p{L}\d_]+/giu, displayGameName)
    .replace(
      /\[(?:(?:tool|group|patch|recent)\.\d+|metric\.[a-z_]+|sample|comparison)(?:\s*[,;]\s*(?:(?:tool|group|patch|recent)\.\d+|metric\.[a-z_]+|sample|comparison))*\]/gi,
      "",
    )
    .replace(/ +([.,;:!?])/g, "$1")
    .replace(/ {2,}/g, " ")
    .trim();
}
