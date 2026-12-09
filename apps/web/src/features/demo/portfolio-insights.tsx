"use client";
import { publishedInsightSchema } from "@/features/demo/portfolio-contracts";
import { usePortfolioResource } from "@/features/demo/use-portfolio-resource";
import { PortfolioNotice } from "@/features/demo/portfolio-notice";
import { Report } from "@/features/diagnostics/report";
import { ReferenceNotice } from "@/features/meta/reference-notice";
import { SiteFooter } from "@/shared/components/site-footer";
import { date } from "@/shared/format";

const nullableInsightSchema = publishedInsightSchema.nullable();

export function PortfolioInsights() {
  const { data, loading, error } = usePortfolioResource(
    "/api/portfolio/insight",
    nullableInsightSchema,
  );
  return (
    <main className="workspace-content" id="main-content">
      <div className="page-heading">
        <div>
          <h1>Insights</h1>
          <p>Uma análise de desempenho registrada pelo Coach.</p>
        </div>
      </div>
      <PortfolioNotice />
      <section className="panel portfolio-instructions">
        <span className="tag">ANÁLISE GRAVADA</span>
        <h2>Como ler este exemplo</h2>
        <p>
          Este relatório foi gerado anteriormente com as partidas do perfil disponível. Seu recorte
          é fixo e não muda com os filtros do histórico. A referência estatística consultada naquela
          ocasião pode diferir da base publicada nesta demonstração.
        </p>
        {data && (
          <p className="help-text">
            Gerado em {date(data.created_at)} · {data.sample_size} partidas · Set{" "}
            {data.filters.set_number ?? "selecionado no relatório original"}.
          </p>
        )}
      </section>
      {loading && <p role="status">Carregando análise gravada…</p>}
      {error && <p role="alert">{error}</p>}
      {!loading && !error && !data && (
        <p>Nenhuma análise válida foi selecionada para esta demonstração.</p>
      )}
      {data && (
        <>
          <ReferenceNotice reference={data.meta_reference} />
          <Report report={data} />
        </>
      )}
      <SiteFooter />
    </main>
  );
}
