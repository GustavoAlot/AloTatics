"use client";
import { Info } from "lucide-react";
import { usePlayer } from "@/features/players/player-provider";
import { date } from "@/shared/format";

export function PortfolioNotice() {
  const { configuration } = usePlayer();
  const portfolio = configuration?.portfolio;
  if (!portfolio) return null;
  const reference = portfolio.reference;
  return (
    <aside className="portfolio-notice" aria-label="Sobre esta demonstração">
      <Info size={21} aria-hidden="true" />
      <div>
        <strong>Projeto de portfólio · demonstração com dados salvos</strong>
        <p>
          Explore partidas reais, estatísticas calculadas e exemplos de análises por IA. Esta versão
          não busca novas contas, não atualiza partidas e não gera respostas novas.
        </p>
        <p className="help-text">
          Referência: {reference.game_count} partidas de lobbies de alto elo BR · Set{" "}
          {reference.set_number} · calculada em {date(reference.updated_at)}. A amostra é histórica
          e não representa necessariamente o meta atual.
        </p>
        <details>
          <summary>Como interpretar os resultados</summary>
          <ul>
            <li>O perfil disponível é um exemplo; o desempenho exibido pertence a ele.</li>
            <li>
              Estatísticas descrevem a amostra coletada. Composições são agrupamentos aproximados;
              frequência e bons resultados não garantem que uma escolha seja a melhor.
            </li>
            <li>
              Os dados mostram o tabuleiro final, sem a sequência de rolagens, economia ou
              posicionamento durante a partida. Respostas de IA podem conter erros.
            </li>
          </ul>
        </details>
      </div>
    </aside>
  );
}
