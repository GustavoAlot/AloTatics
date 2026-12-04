"use client";

import Image from "next/image";
import { useEffect, useId, useState } from "react";
import { displayGameName } from "@/shared/presentation";
import { catalogRelease, loadCatalog, resolveAsset } from "./catalog";
import type { AssetCatalog, AssetKind, AssetScope } from "./contracts";

export function GameAsset({
  id,
  kind,
  scope,
  compact = false,
  size = 32,
  stars,
}: {
  id: string;
  kind: AssetKind;
  scope: AssetScope;
  compact?: boolean;
  size?: 24 | 32 | 40 | 64;
  stars?: number;
}) {
  const release = catalogRelease(scope);
  const releaseKey = release ? `${release.set}:${release.version}` : "unknown";
  const [loaded, setLoaded] = useState<{ key: string; catalog: AssetCatalog | null } | null>(null);
  const tooltipId = useId();
  const [failedUrl, setFailedUrl] = useState<string | null>(null);
  const [tooltipDismissed, setTooltipDismissed] = useState(false);
  useEffect(() => {
    let active = true;
    const promise = loadCatalog({ set_number: scope.set_number, patch: scope.patch });
    promise?.then(
      (catalog) => {
        if (active) setLoaded({ key: releaseKey, catalog });
      },
      () => {
        if (active) setLoaded({ key: releaseKey, catalog: null });
      },
    );
    return () => {
      active = false;
    };
  }, [scope.set_number, scope.patch, releaseKey]);

  const catalog = loaded?.key === releaseKey ? loaded.catalog : null;
  const asset = catalog ? resolveAsset(catalog, kind, id, scope) : null;
  const hasImage = Boolean(asset?.url && asset.url !== failedUrl);
  const showFallbackName = compact && !hasImage && (!release || loaded?.key === releaseKey);
  const name = asset?.name || displayGameName(id) || "Não informado";
  const label = stars ? `${name} · ${stars} ${stars === 1 ? "estrela" : "estrelas"}` : name;
  return (
    <span
      className={`game-asset game-asset-${kind}${compact ? " game-asset-compact" : ""}`}
      title={label}
      onFocus={() => setTooltipDismissed(false)}
      onMouseEnter={() => setTooltipDismissed(false)}
      onKeyDown={(event) => {
        if (event.key === "Escape") setTooltipDismissed(true);
      }}
      tabIndex={compact ? 0 : undefined}
      role={compact ? "img" : undefined}
      aria-label={compact ? label : undefined}
      aria-describedby={compact ? tooltipId : undefined}
    >
      <span className="game-asset-visual" style={{ width: size, height: size }}>
        {asset?.url && asset.url !== failedUrl ? (
          <Image
            src={asset.url}
            alt=""
            aria-hidden="true"
            width={size}
            height={size}
            className={`game-asset-image game-asset-image-${kind}`}
            sizes={`${size}px`}
            onError={() => setFailedUrl(asset.url)}
          />
        ) : (
          <span className="game-asset-fallback" aria-hidden="true">
            {name.slice(0, 2).toUpperCase()}
          </span>
        )}
      </span>
      {stars && (
        <span className="game-asset-stars" aria-hidden="true">
          {"★".repeat(Math.min(stars, 4))}
        </span>
      )}
      {showFallbackName && (
        <span className="game-asset-fallback-label" aria-hidden="true">
          {name}
        </span>
      )}
      {compact ? (
        <span
          className="game-asset-tooltip"
          id={tooltipId}
          role="tooltip"
          hidden={tooltipDismissed}
        >
          {label}
        </span>
      ) : (
        <span className="game-asset-name">{name}</span>
      )}
    </span>
  );
}
