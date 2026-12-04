import Link from "next/link";
import { ChartNoAxesCombined, Crosshair, History, MessageSquare } from "lucide-react";
import { Brand } from "@/shared/components/brand";
import { SiteFooter } from "@/shared/components/site-footer";
import { TacticalBoard } from "@/features/players/tactical-board";

const features = [
  {
    icon: ChartNoAxesCombined,
    title: "Conheça seus resultados",
    text: "Acompanhe sua colocação média, taxa de Top 4 e os resultados das suas sinergias.",
  },
  {
    icon: History,
    title: "Reveja suas partidas",
    text: "Consulte seu histórico e confira as unidades, itens e sinergias do tabuleiro final.",
  },
  {
    icon: MessageSquare,
    title: "Encontre seu próximo foco",
    text: "Tire dúvidas sobre suas partidas e consulte recomendações do treinador de IA.",
  },
];

export default function HomePage() {
  return (
    <div className="landing">
      <header className="landing-nav">
        <Brand compact />
        <nav aria-label="Navegação principal">
          <a href="#features">Como funciona</a>
          <Link className="button button-small button-secondary" href="/overview">
            Abrir aplicativo
          </Link>
        </nav>
      </header>
      <main id="main-content">
        <section className="hero">
          <div className="hero-copy">
            <span className="eyebrow">
              <Crosshair size={15} /> ANÁLISE PÓS-PARTIDA DE TFT
            </span>
            <h1>
              O próximo nível
              <br />
              começa com
              <br />
              <em>uma nova leitura.</em>
            </h1>
            <p>
              Entenda seus resultados, reveja suas partidas e descubra onde melhorar. Seu histórico
              de TFT com uma nova perspectiva.
            </p>
            <div className="hero-actions">
              <Link className="button button-primary" href="/overview">
                <Crosshair size={18} /> Ver meu desempenho
              </Link>
              <a className="text-link" href="#features">
                Como funciona
              </a>
            </div>
          </div>
          <TacticalBoard />
        </section>
        <section id="features" className="approach-section">
          <div className="section-heading">
            <div>
              <span className="eyebrow">SEU HISTÓRICO, MAIS CLARO</span>
              <h2>Veja o que suas partidas contam.</h2>
            </div>
          </div>
          <div className="pillar-grid">
            {features.map(({ icon: Icon, title, text }) => (
              <article className="pillar" key={title}>
                <div className="pillar-icon">
                  <Icon size={22} />
                </div>
                <h3>{title}</h3>
                <p>{text}</p>
              </article>
            ))}
          </div>
        </section>
      </main>
      <SiteFooter />
    </div>
  );
}
