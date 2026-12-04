import type { Metadata } from "next";
import { PerformanceView } from "@/features/analytics/performance-view";
export const metadata: Metadata = { title: "Visão geral" };
export default function OverviewPage() {
  return <PerformanceView />;
}
