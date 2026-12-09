import type { Metadata } from "next";
import "./globals.css";
import "@/features/diagnostics/styles.css";
import "@/features/coach/styles.css";
import "@/features/knowledge/styles.css";
import "@/features/activity/styles.css";
import "@/features/players/styles.css";
import "@/features/game-assets/styles.css";
import "@/features/demo/styles.css";

export const metadata: Metadata = {
  title: { default: "AloTactics — AI-Powered TFT Coaching Platform", template: "%s | AloTactics" },
  description:
    "Play smarter. Climb higher. Seu histórico, resultados e treinador de análise pós-partida de Teamfight Tactics.",
  robots: { index: false, follow: false },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="pt-BR">
      <body>
        <a className="skip-link" href="#main-content">
          Pular para o conteúdo
        </a>
        {children}
      </body>
    </html>
  );
}
