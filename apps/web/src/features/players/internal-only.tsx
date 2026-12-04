"use client";
import type { ReactNode } from "react";
import Link from "next/link";
import { usePlayer } from "@/features/players/player-provider";
export function InternalOnly({ children }: { children: ReactNode }) {
  const { configuration } = usePlayer();
  if (configuration?.mode === "local") return children;
  return (
    <main className="workspace-content" id="main-content">
      <div className="notice">
        <p>
          Esta área é interna ao desenvolvimento. <Link href="/overview">Abrir demonstração</Link>
        </p>
      </div>
    </main>
  );
}
