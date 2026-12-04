import type { Metadata } from "next";
import { KnowledgeView } from "@/features/knowledge/knowledge-view";
export const metadata: Metadata = { title: "Base de conhecimento" };
export default function KnowledgePage() {
  return <KnowledgeView />;
}
