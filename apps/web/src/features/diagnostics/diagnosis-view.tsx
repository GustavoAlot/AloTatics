"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { CheckCircle2, FileSearch, Lightbulb, LoaderCircle, Sparkles, Target } from "lucide-react";
import { displayAnalysisText } from "@/shared/presentation";
import { ApiError } from "@/shared/http";
import { fetchDiagnosis, generateDiagnosis } from "@/features/diagnostics/api";
import type { DiagnosisReport, DiagnosisState } from "@/features/diagnostics/contracts";
import { usePlayer } from "@/features/players/player-provider";
import { date } from "@/shared/format";
import { FilterBar } from "@/features/analytics/filter-bar";
import { SiteFooter } from "@/shared/components/site-footer";
import { RecordedCoachExample } from "@/features/demo/recorded-example";

function Report({ report }: { report: DiagnosisReport }) {
  const sections = [
    { title: "Pontos fortes", items: report.diagnosis.strengths, icon: CheckCircle2 },
    { title: "Pontos de atenção", items: report.diagnosis.weaknesses, icon: Target },
    { title: "Observações", items: report.diagnosis.observations, icon: FileSearch },
    {
      title: "Possibilidades para investigar",
      items: report.diagnosis.hypotheses,
      icon: Lightbulb,
    },
  ].filter((section) => section.items.length > 0);
  return (
    <>
      <section className="panel diagnosis-summary">
        <div className="panel-heading">
          <h2>
            <Sparkles size={18} /> Seu desempenho em perspectiva
          </h2>
          <span className="tag">ANÁLISE POR IA</span>
        </div>
        <div className="diagnosis-summary-body">
          <p>{displayAnalysisText(report.diagnosis.summary)}</p>
          <span>
            {report.sample_size} partidas ·{" "}
            {report.source === "demo" ? "Dados fictícios" : "Histórico Riot"} ·{" "}
            {date(report.created_at)}
          </span>
        </div>
      </section>
      <div className="diagnosis-grid">
        {sections.map(({ title, items, icon: Icon }) => (
          <section className="panel" key={title}>
            <div className="panel-heading">
              <h2>
                <Icon size={18} />
                {title}
              </h2>
            </div>
            <div className="finding-list">
              {items.map((item, index) => (
                <article key={index}>
                  <h3>{displayAnalysisText(item.title)}</h3>
                  <p>{displayAnalysisText(item.description)}</p>
                </article>
              ))}
            </div>
          </section>
        ))}
      </div>
      {report.diagnosis.recommendations.length > 0 && (
        <section className="panel recommendations-panel">
          <div className="panel-heading">
            <h2>
              <Target size={18} /> O que melhorar
            </h2>
          </div>
          <div className="finding-list">
            {report.diagnosis.recommendations.map((item, index) => (
              <article key={index}>
                <h3>{displayAnalysisText(item.title)}</h3>
                <p>{displayAnalysisText(item.action)}</p>
              </article>
            ))}
          </div>
        </section>
      )}
      <p className="chart-caption">
        Orientações de IA com base nas partidas selecionadas. Possibilidades sugeridas podem
        precisar de confirmação.
      </p>
    </>
  );
}

export function DiagnosisView() {
  const { selected, dashboard, filters, busy, configuration, setProfileLocked } = usePlayer();
  const [record, setRecord] = useState<{ key: string; state: DiagnosisState } | null>(null);
  const [problem, setProblem] = useState<{ key: string; error: ApiError } | null>(null);
  const [generating, setGenerating] = useState(false);
  useEffect(() => {
    setProfileLocked(generating);
    return () => setProfileLocked(false);
  }, [generating, setProfileLocked]);
  const playerId = selected?.id;
  const key = JSON.stringify([playerId, filters]);
  const current = record?.key === key ? record.state : null;
  const error = problem?.key === key ? problem.error : null;
  const capability = current?.capability ?? configuration?.ai;
  useEffect(() => {
    if (!playerId) return;
    const controller = new AbortController();
    let active = true;
    fetchDiagnosis(playerId, filters, controller.signal)
      .then((state) => {
        if (active) {
          setRecord({ key, state });
          setProblem(null);
        }
      })
      .catch((caught) => {
        if (active)
          setProblem({
            key,
            error:
              caught instanceof ApiError
                ? caught
                : new ApiError("Não foi possível carregar o diagnóstico.", "offline"),
          });
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, [playerId, filters, key]);
  async function generate(refresh = false) {
    if (!playerId) return;
    setGenerating(true);
    setProblem(null);
    try {
      const state = await generateDiagnosis(playerId, filters, refresh);
      setRecord({ key, state });
    } catch (caught) {
      setProblem({
        key,
        error:
          caught instanceof ApiError
            ? caught
            : new ApiError("Não foi possível gerar o diagnóstico.", "generation_error"),
      });
      try {
        const state = await fetchDiagnosis(playerId, filters);
        setRecord({ key, state });
      } catch {}
    } finally {
      setGenerating(false);
    }
  }
  const canGenerate = Boolean(
    playerId &&
    dashboard &&
    dashboard.metrics.match_count >= 5 &&
    capability?.enabled &&
    !busy &&
    !generating,
  );
  if (configuration?.mode === "public_demo")
    return (
      <main className="workspace-content" id="main-content">
        <div className="page-heading">
          <div>
            <span className="eyebrow">INSIGHTS · DEMONSTRAÇÃO</span>
            <h1>Descubra onde você pode melhorar.</h1>
            <p>Veja um exemplo de orientação para partidas fictícias.</p>
          </div>
        </div>
        <RecordedCoachExample />
        <SiteFooter />
      </main>
    );
  return (
    <main className="workspace-content" id="main-content">
      <div className="page-heading">
        <div>
          <span className="eyebrow">ALOTACTICS INSIGHTS</span>
          <h1>Descubra onde você pode melhorar.</h1>
          <p>Pontos fortes, pontos de atenção e recomendações para suas próximas partidas.</p>
        </div>
      </div>
      <fieldset className="diagnosis-controls" disabled={generating}>
        <FilterBar />
      </fieldset>
      <section className="panel diagnosis-actions">
        <div className="diagnosis-action-copy">
          <h2>Uma nova leitura das suas partidas.</h2>
          <p>
            {dashboard
              ? `${dashboard.metrics.match_count} partidas selecionadas.`
              : "Selecione um perfil para começar."}
          </p>
          <p className="help-text">
            Ao gerar, suas métricas são enviadas ao Google Gemini.{" "}
            <Link href="/privacy">Dados e privacidade</Link>
          </p>
          {capability && !capability.enabled && (
            <p className="ai-unavailable">
              A análise por IA está indisponível no momento. Você pode consultar os relatórios
              salvos.
            </p>
          )}
          {dashboard && dashboard.metrics.match_count < 5 && (
            <p className="ai-unavailable">
              Selecione pelo menos cinco partidas elegíveis. As métricas continuam disponíveis.
            </p>
          )}
        </div>
        <div className="diagnosis-buttons">
          <button
            className="button button-primary"
            disabled={!canGenerate}
            onClick={() => void generate()}
          >
            {generating ? <LoaderCircle className="spin" size={17} /> : <Sparkles size={17} />}{" "}
            {generating
              ? "Gerando diagnóstico…"
              : current?.report
                ? "Analisar partidas atuais"
                : "Gerar diagnóstico"}
          </button>
          {current?.report && (
            <button
              className="button button-secondary button-small"
              disabled={!canGenerate}
              onClick={() => void generate(true)}
            >
              Gerar novamente
            </button>
          )}
        </div>
      </section>
      {generating && (
        <div className="notice" role="status">
          <LoaderCircle className="spin" size={20} />
          <p>Preparando sua análise…</p>
        </div>
      )}
      {error && (
        <div className="data-error" role="alert">
          <strong>Não foi possível concluir a operação</strong>
          <p>
            {error.message}
            {error.retryAfter ? ` Aguarde pelo menos ${error.retryAfter} segundos.` : ""}
          </p>
          <span>O último diagnóstico válido, se houver, continua salvo.</span>
        </div>
      )}
      {current?.stale && (
        <div className="notice">
          <p>
            <strong>Esta análise usa um histórico anterior.</strong> Analise as partidas atuais para
            incluir os novos resultados e filtros.
          </p>
        </div>
      )}
      {current?.report ? (
        <>
          <div className="report-provenance">
            <span className="tag">{current.cached ? "DIAGNÓSTICO SALVO" : "NOVA GERAÇÃO"}</span>
            <span>
              {current.report.source === "demo"
                ? "Análise de dados simulados"
                : "Análise de dados oficiais salvos"}
            </span>
          </div>
          <Report report={current.report} />
        </>
      ) : (
        !generating && (
          <section className="panel diagnosis-empty">
            <Sparkles size={30} />
            <h2>
              {selected && !current && !error
                ? "Carregando o estado do diagnóstico…"
                : "Sua análise aparece aqui."}
            </h2>
            <p>
              Selecione um perfil e clique em Gerar diagnóstico para conhecer seus pontos fortes e o
              que melhorar.
            </p>
          </section>
        )
      )}
      <SiteFooter />
    </main>
  );
}
