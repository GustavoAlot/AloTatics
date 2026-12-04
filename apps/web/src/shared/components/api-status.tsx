"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, LoaderCircle, RefreshCw, Server, Unplug } from "lucide-react";
import { API_URL } from "@/shared/http";
import { fetchHealth } from "@/shared/health";
import type { Health } from "@/shared/contracts/health";

type State = { status: "loading" } | { status: "error" } | { status: "ready"; health: Health };

export function ApiStatus() {
  const [state, setState] = useState<State>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    const timeout = setTimeout(() => controller.abort(), 5000);
    fetchHealth(controller.signal)
      .then((health) => {
        if (active) setState({ status: "ready", health });
      })
      .catch(() => {
        if (active) setState({ status: "error" });
      })
      .finally(() => clearTimeout(timeout));
    return () => {
      active = false;
      clearTimeout(timeout);
      controller.abort();
    };
  }, [attempt]);

  const ready = state.status === "ready";
  return (
    <section className="panel api-panel" aria-labelledby="api-heading">
      <div className="panel-heading">
        <h2 id="api-heading">
          <Server size={18} /> Estado da API
        </h2>
        <button
          className="icon-button"
          disabled={state.status === "loading"}
          aria-label="Verificar API novamente"
          onClick={() => {
            setState({ status: "loading" });
            setAttempt((value) => value + 1);
          }}
        >
          <RefreshCw size={16} />
        </button>
      </div>
      <div className="api-result" role="status" aria-live="polite">
        {state.status === "loading" ? (
          <LoaderCircle className="spin" size={23} />
        ) : ready ? (
          <CheckCircle2 className="positive" size={23} />
        ) : (
          <Unplug className="warning" size={23} />
        )}
        <div>
          <strong>
            {state.status === "loading"
              ? "Verificando conexão…"
              : ready
                ? "API respondendo"
                : "API indisponível"}
          </strong>
          <p>
            {state.status === "loading"
              ? "Consultando o health check local."
              : ready
                ? `${state.health.service} · v${state.health.version}`
                : "Inicie o backend e tente novamente. O workspace continua acessível."}
          </p>
        </div>
      </div>
      <dl className="api-details">
        <div>
          <dt>Endpoint</dt>
          <dd>
            <code>{API_URL}/health</code>
          </dd>
        </div>
        <div>
          <dt>Ambiente</dt>
          <dd>
            {ready
              ? { development: "Desenvolvimento", test: "Teste", production: "Produção" }[
                  state.health.environment
                ]
              : "Aguardando API"}
          </dd>
        </div>
        <div>
          <dt>Escopo do check</dt>
          <dd>Disponibilidade do processo</dd>
        </div>
      </dl>
      <p className="help-text">Este check não verifica Riot, banco de dados ou modelos de IA.</p>
    </section>
  );
}
