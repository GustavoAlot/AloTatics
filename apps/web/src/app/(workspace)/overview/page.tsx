import type { Metadata } from "next";
import { PerformanceView } from "@/components/performance-view";
export const metadata: Metadata = { title: "Visão geral" };
export default function OverviewPage() {
  return <PerformanceView />;
}
