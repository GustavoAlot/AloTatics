import type { Metadata } from "next";
import Link from "next/link";
import { Brand } from "@/shared/components/brand";
import { SiteFooter } from "@/shared/components/site-footer";
export const metadata: Metadata = { title: "Dados e privacidade" };
export default function PrivacyPage() {
  return (
    <main className="workspace-content" id="main-content">
      <Brand />
      <div className="page-heading">
        <div>
          <span className="eyebrow">TRANSPARÊNCIA</span>
          <h1>Dados e privacidade.</h1>
          <p>Saiba como seus dados são usados.</p>
        </div>
      </div>
      <section className="panel recorded-example">
        <h2>Demonstração pública</h2>
        <p>
          Os perfis e partidas são fictícios. A orientação de IA é um exemplo gravado com a demo.
          Esta versão não aceita conversas ao vivo, consultas Riot ou uploads e não envia suas
          perguntas para provedores de IA.
        </p>
        <h2>Análises e conversas</h2>
        <p>
          No aplicativo com as integrações habilitadas, suas partidas, relatórios e conversas são
          salvos. Ao pedir uma resposta, sua pergunta e parte da conversa são enviadas ao Gemini. Os
          dados automáticos das partidas omitem nome, Riot ID, PUUID, IDs e ranking; o texto que
          você escreve não é anonimizado automaticamente. Consultas semânticas também são enviadas
          ao Google para encontrar textos de apoio relevantes.
        </p>
        <p>
          O provedor pode usar conteúdo do serviço gratuito para melhoria de produtos, conforme seus
          termos. Confira{" "}
          <a
            className="text-link"
            href="https://aistudio.google.com/docs/terms"
            target="_blank"
            rel="noreferrer"
          >
            os termos do Gemini
          </a>
          . Não envie credenciais ou informações pessoais nas perguntas.
        </p>
        <h2>Imagens do jogo</h2>
        <p>
          Retratos e ícones vêm do catálogo oficial Data Dragon da Riot. O servidor do site pode
          buscar e armazenar essas imagens em cache. Essas consultas usam apenas a versão e o
          arquivo da imagem, sem enviar seu Riot ID, histórico ou conversas.
        </p>
        <h2>Navegador e registros</h2>
        <p>
          O navegador pode guardar o perfil escolhido e um identificador anônimo de sessão para o
          limite de uso de IA. O servidor registra metadados de requisições, sem os textos das
          perguntas nos logs da aplicação. Hospedagem pode manter registros técnicos próprios. O
          aplicativo não usa analytics ou publicidade.
        </p>
        <h2>Sobre as recomendações</h2>
        <p>
          Recomendações são geradas por IA e podem conter erros. O aplicativo analisa partidas
          concluídas e não fornece assistência dinâmica durante o jogo. AloTactics é independente e
          não é endossado pela Riot Games.
        </p>
        <Link className="button button-secondary" href="/overview">
          Voltar ao aplicativo
        </Link>
      </section>
      <SiteFooter />
    </main>
  );
}
