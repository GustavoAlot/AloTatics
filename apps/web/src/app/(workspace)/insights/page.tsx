import type { Metadata } from "next";
import { DiagnosisView } from "@/components/diagnosis-view";
export const metadata: Metadata = { title: "Insights de desempenho" };
export default function InsightsPage() {
  return <DiagnosisView />;
}
