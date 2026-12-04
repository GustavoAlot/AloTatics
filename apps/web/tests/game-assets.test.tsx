import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expect, test } from "vitest";
import { GameAsset } from "@/features/game-assets/game-asset";
import { catalogRelease, loadCatalog, resolveAsset } from "@/features/game-assets/catalog";

test("exact historical patches and unknown-version scopes never switch sets", async () => {
  expect(catalogRelease({ set_number: 13, patch: "14.23" })?.version).toBe("14.23.1");
  expect(catalogRelease({ set_number: 18, patch: "TFT Unreal Version ?.?.?.?" })?.version).toBe(
    "16.22.1",
  );
  expect(loadCatalog({ set_number: 99, patch: "99.1" })).toBeNull();
  const scope = { set_number: 19, patch: "unknown" };
  const catalog = await loadCatalog(scope);
  expect(catalog).not.toBeNull();
  expect(resolveAsset(catalog!, "champion", "toString", scope)).toBeNull();
  expect(
    resolveAsset(catalog!, "champion", "DA_19_Ahri", { set_number: 18, patch: "unknown" }),
  ).toBeNull();
});

test("modern square icons and unique case variations resolve to official files", async () => {
  const scope = { set_number: 19, patch: "unknown" };
  const catalog = (await loadCatalog(scope))!;
  const icon = resolveAsset(catalog, "champion", "da_19_ahri", scope);
  expect(icon?.name).toBe("Ahri");
  expect(icon?.url).toBe(
    "https://ddragon.leagueoflegends.com/cdn/16.23.1/img/tft-champion/DA_19_Ahri.png",
  );
});

test("the authored demo trait alias never applies to real observations", async () => {
  const scope = { set_number: 13, patch: "14.24" };
  const catalog = (await loadCatalog(scope))!;
  expect(resolveAsset(catalog, "trait", "TFT13_Conqueror", scope)).toBeNull();
  expect(resolveAsset(catalog, "trait", "TFT13_Conqueror", { ...scope, demo: true })?.name).toBe(
    "Conquistador",
  );
});

test("portraits expose names/stars and retain a readable fallback after an image failure", async () => {
  const { container } = render(
    <GameAsset
      kind="champion"
      id="DA_19_Ahri"
      scope={{ set_number: 19, patch: "unknown" }}
      compact
      stars={2}
    />,
  );
  const portrait = await screen.findByRole("img", { name: "Ahri · 2 estrelas" });
  await waitFor(() => expect(container.querySelector("img")).not.toBeNull());
  expect(portrait.getAttribute("tabindex")).toBe("0");
  fireEvent.focus(portrait);
  fireEvent.keyDown(portrait, { key: "Escape" });
  expect(screen.getByRole("tooltip", { hidden: true }).hasAttribute("hidden")).toBe(true);
  fireEvent.error(container.querySelector("img")!);
  expect(container.querySelector("img")).toBeNull();
  expect(container.querySelector(".game-asset-fallback-label")?.textContent).toBe("Ahri");
});

test("changing the scope cannot retain the previous set's portrait", async () => {
  const { container, rerender } = render(
    <GameAsset
      kind="champion"
      id="DA_19_Ahri"
      scope={{ set_number: 19, patch: "unknown" }}
      compact
    />,
  );
  await waitFor(() => expect(container.querySelector("img")).not.toBeNull());
  rerender(
    <GameAsset
      kind="champion"
      id="DA_19_Ahri"
      scope={{ set_number: 18, patch: "unknown" }}
      compact
    />,
  );
  expect(container.querySelector("img")).toBeNull();
});
