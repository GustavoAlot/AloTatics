"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ChartNoAxesCombined, History, LayoutDashboard, MessageSquare } from "lucide-react";
import { Brand } from "@/shared/components/brand";
import { usePlayer } from "@/features/players/player-provider";
import { PlayerControls } from "@/features/players/player-controls";
import { isPortfolioDeployment } from "@/shared/readiness";

const navigation = [
  { label: "Visão geral", icon: LayoutDashboard, href: "/overview" },
  { label: "Histórico de partidas", icon: History, href: "/history" },
  { label: "Treinador IA", icon: MessageSquare, href: "/coach" },
  { label: "Insights", icon: ChartNoAxesCombined, href: "/insights" },
];

export function WorkspaceShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { configuration, busy } = usePlayer();
  return (
    <div className="workspace">
      <aside className="sidebar">
        <Brand />
        <nav className="workspace-nav" aria-label="Navegação principal">
          {navigation.map(({ label, icon: Icon, href }) => {
            const active =
              pathname === href || (href === "/history" && pathname.startsWith("/matches/"));
            return (
              <Link
                key={href}
                href={href}
                className={active ? "nav-item active" : "nav-item"}
                aria-current={active ? "page" : undefined}
              >
                <Icon size={18} />
                <span>{label}</span>
              </Link>
            );
          })}
        </nav>
        <div className="sidebar-bottom">
          <p>
            Play smarter.<small>Climb higher.</small>
          </p>
        </div>
      </aside>
      <div className="workspace-body">
        <header className="workspace-topbar">
          <PlayerControls />
        </header>
        {isPortfolioDeployment() && busy && !configuration && (
          <p className="public-demo-banner" role="status">
            Preparando a demonstração… A hospedagem gratuita pode levar cerca de um minuto para
            iniciar após um período sem visitas. As partidas e exemplos salvos aparecerão em
            seguida.
          </p>
        )}
        {configuration?.mode === "public_demo" && (
          <p className="public-demo-banner">
            {configuration.portfolio
              ? "Portfólio com partidas reais já coletadas. Estatísticas históricas e respostas de IA gravadas, sem atualização ao vivo."
              : "Demonstração com perfis e partidas fictícios. As respostas de IA são exemplos gravados."}
          </p>
        )}
        {children}
      </div>
    </div>
  );
}
