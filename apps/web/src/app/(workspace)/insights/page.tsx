import type { Metadata } from "next";
import { DiagnosisView } from "@/features/diagnostics/diagnosis-view";
export const metadata: Metadata = { title: "Insights de desempenho" };
export default function InsightsPage() {
  return <DiagnosisView />;
}
