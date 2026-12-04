import type { Metadata } from "next";
import { PerformanceView } from "@/components/performance-view";
export const metadata: Metadata = { title: "Histórico de partidas" };
export default function HistoryPage() {
  return <PerformanceView historyOnly />;
}
