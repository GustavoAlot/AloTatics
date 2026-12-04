import type { Metadata } from "next";
import { MatchDetail } from "@/components/match-detail";
export const metadata: Metadata = { title: "Detalhes da partida" };
export default async function MatchPage({
  params,
}: {
  params: Promise<{ playerId: string; matchId: string }>;
}) {
  const { playerId, matchId } = await params;
  return <MatchDetail playerId={playerId} matchId={matchId} />;
}
