import {
  assetCatalogSchema,
  type AssetCatalog,
  type AssetKind,
  type AssetScope,
} from "./contracts";

// Explicit snapshots: do not silently apply the current set's art to older matches.
const releases = [
  { set: 13, version: "14.23.1", load: () => import("./catalogs/13-14.23.1.json") },
  { set: 13, version: "14.24.1", load: () => import("./catalogs/13-14.24.1.json") },
  { set: 15, version: "15.16.1", load: () => import("./catalogs/15-15.16.1.json") },
  { set: 15, version: "15.17.1", load: () => import("./catalogs/15-15.17.1.json") },
  { set: 16, version: "15.24.1", load: () => import("./catalogs/16-15.24.1.json") },
  { set: 18, version: "16.22.1", load: () => import("./catalogs/18-16.22.1.json") },
  { set: 19, version: "16.23.1", load: () => import("./catalogs/19-16.23.1.json") },
];

const pending = new Map<string, Promise<AssetCatalog>>();

export function catalogRelease(scope: AssetScope) {
  const compatible = releases.filter((release) => release.set === scope.set_number);
  return (
    compatible.find((release) => release.version.startsWith(`${scope.patch}.`)) || compatible.at(-1)
  );
}

export function loadCatalog(scope: AssetScope): Promise<AssetCatalog> | null {
  const release = catalogRelease(scope);
  if (!release) return null;
  const key = `${release.set}:${release.version}`;
  if (!pending.has(key)) {
    pending.set(
      key,
      release.load().then(({ default: source }) => {
        const catalog = assetCatalogSchema.parse(source);
        if (catalog.set !== release.set || catalog.version !== release.version)
          throw new Error("Incompatible asset catalog");
        return catalog;
      }),
    );
  }
  return pending.get(key)!;
}

export function resolveAsset(
  catalog: AssetCatalog,
  kind: AssetKind,
  id: string,
  scope: AssetScope,
) {
  if (catalog.set !== scope.set_number) return null;
  // This authored demo fixture predates the catalog integration; never rewrite stored observations.
  const identifier =
    scope.demo && scope.set_number === 13 && kind === "trait" && id === "TFT13_Conqueror"
      ? "TFT13_Warband"
      : id;
  const entries = catalog[kind];
  let entry = Object.hasOwn(entries, identifier) ? entries[identifier] : undefined;
  if (!entry) {
    // Riot occasionally changes identifier case. Accept it only when the match is unique.
    const candidates = Object.keys(entries).filter(
      (key) => key.toLowerCase() === identifier.toLowerCase(),
    );
    if (candidates.length === 1) entry = entries[candidates[0]];
  }
  if (!entry) return null;
  return {
    name: entry.name,
    url:
      entry.file && !entry.file.includes("..")
        ? `https://ddragon.leagueoflegends.com/cdn/${catalog.version}/img/tft-${kind}/${encodeURIComponent(entry.file)}`
        : null,
  };
}
