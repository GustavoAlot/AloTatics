"use client";
import { usePlayer } from "@/features/players/player-provider";
export function IntegrationStatus() {
  const { configuration } = usePlayer();
  return (
    <>
      <div className="notice">
        <p>
          <strong>
            {!configuration
              ? "Aguardando configuração da API"
              : configuration.riot_enabled
                ? "Riot habilitada no backend local"
                : "Riot desativada ou sem chave configurada"}
          </strong>
          <br />O valor da chave nunca é enviado ao navegador. A consulta real é iniciada pelo
          formulário do dashboard; navegar pelo histórico salvo não consulta a Riot.
        </p>
      </div>
      <div className="notice">
        <p>
          <strong>
            {configuration?.ai.enabled
              ? "Gemini habilitado no backend local"
              : "Geração de IA indisponível ou desativada"}
          </strong>
          <br />
          {configuration?.ai.model
            ? `Modelo solicitado: ${configuration.ai.model}. `
            : "Nenhum modelo informado. "}
          O diagnóstico é gerado apenas ao solicitar em Insights. Consultar relatórios salvos não
          faz uma nova chamada ao modelo.
        </p>
      </div>
    </>
  );
}
