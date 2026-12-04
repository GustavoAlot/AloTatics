import type { Metadata } from "next";
import { KnowledgeView } from "@/components/knowledge-view";
export const metadata: Metadata = { title: "Base de conhecimento" };
export default function KnowledgePage() {
  return <KnowledgeView />;
}
