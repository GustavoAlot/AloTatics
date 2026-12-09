import { CheckCircle2, FileSearch, Lightbulb, Sparkles, Target } from "lucide-react";
import { displayAnalysisText } from "@/shared/presentation";
import { date } from "@/shared/format";

export type ReportContent = {
  created_at: string;
  sample_size: number;
  source: "demo" | "riot";
  diagnosis: {
    summary: string;
    strengths: { title: string; description: string }[];
    weaknesses: { title: string; description: string }[];
    observations: { title: string; description: string }[];
    hypotheses: { title: string; description: string }[];
    recommendations: { title: string; action: string }[];
  };
  retrieval?: { included_source_ids: string[] } | null;
};

export function Report({ report }: { report: ReportContent }) {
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
    <div className="diagnosis-report">
      <section className="panel diagnosis-summary">
        <div className="panel-heading">
          <h2>
            <Sparkles size={18} /> Seu desempenho em perspectiva
          </h2>
          <span className="tag">ANÁLISE POR IA</span>
        </div>
        <div className="diagnosis-summary-body">
          <p>{displayAnalysisText(report.diagnosis.summary)}</p>
          {report.retrieval && report.retrieval.included_source_ids.length === 0 && (
            <p className="help-text">
              Esta análise usa o histórico salvo. Não foi possível usar os textos de apoio nesta
              análise.
            </p>
          )}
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
    </div>
  );
}
