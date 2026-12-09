# AloTactics

**Plataforma de coaching de TFT com IA** · _Play smarter. Climb higher._

[English](README.md) | **Português (Brasil)**

O AloTactics é um projeto de portfólio de engenharia de software e IA para aprender com o histórico de partidas de Teamfight Tactics. Ele combina estatísticas calculadas em código, um treinador conversacional e recuperação de conhecimento com RAG para explicar resultados observados e conceitos do jogo. O objetivo é o aprendizado após a partida, sem assistência durante o jogo.

> **Sobre a demonstração pública:** o site é uma versão de consulta com uma base histórica revisada. Ele exibe partidas salvas, estatísticas já calculadas e respostas selecionadas que foram geradas anteriormente. Ele **não** consulta novos perfis na Riot, atualiza o meta atual ou gera novas respostas do Gemini para visitantes. Os fluxos interativos completos estão implementados na aplicação local privada.

[Abrir a demonstração](https://alo-tatics-bay.vercel.app) · [Verificar a API pública](https://alotactics-portfolio-api.onrender.com/health/ready) · [Arquitetura](docs/architecture/overview.md) · [Material de aprendizado](docs/learning)

A interface e o material de aprendizado estão em português brasileiro. O código e a documentação técnica principal estão em inglês.

## Intuito e escopo

Criei o AloTactics a partir da minha paixão por TFT e estatística, e da vontade de aproximar esses interesses dos meus estudos de engenharia de software e IA. A motivação é transformar perguntas sobre composições, itens e desempenho do jogador em uma oportunidade de aprender como pipelines de dados, análise estatística e modelos de linguagem funcionam juntos em uma aplicação utilizável.

O projeto explora a construção de uma aplicação de IA cujo funcionamento possa ser inspecionado: obter e normalizar observações, calcular estatísticas em código, recuperar conhecimento relevante, limitar o acesso do modelo e registrar as execuções. Também oferece exemplos concretos de arquitetura e implementação para entrevistas de engenharia.

É uma demonstração independente de portfólio, não um produto oficial da Riot, um substituto de grandes plataformas estatísticas ou um serviço de treinamento competitivo com eficácia comprovada. Não automatiza jogadas, modifica o cliente ou fornece recomendações dinâmicas durante uma partida.

## O que é possível usar

| Área                    | Portfólio público                                                                              | Aplicação local privada                                                             |
| ----------------------- | ---------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------- |
| Visão geral e histórico | Perfil publicado, métricas salvas, filtros e detalhes das partidas                             | Perfis fictícios e sincronização autorizada de perfis pela Riot                     |
| Referência estatística  | Grupos já calculados de campeões, itens, builds, sinergias e núcleos aproximados de composição | Coleta explícita e limitada de partidas de alto elo e reconstrução das estatísticas |
| Coach                   | Duas conversas selecionadas e gravadas                                                         | Novas conversas por perfil, com ferramentas limitadas, histórico e RAG              |
| Insights                | Último relatório válido, com sua data e seu escopo originais                                   | Geração explícita de diagnósticos com Gemini e relatórios persistidos               |
| Operação                | Endpoints públicos de leitura                                                                  | Registros privados de execução, avaliações, indexação, auditoria e backups          |

### Dados publicados

O snapshot do portfólio preparado em **9 de dezembro de 2026** contém:

- **556 partidas de referência do Set 19**, obtidas em uma coleta limitada a partir de contas de alto elo do servidor brasileiro, com **4.448 quadros finais**.
- **69 partidas salvas** do perfil real selecionado, **FOUR vakio#br1**. Elas são separadas da amostra de referência; os filtros normais de set e fila continuam valendo.
- **Dois trechos de conversa com sete respostas salvas do modelo**. Falhas, respostas insuficientes e respostas de recuperação foram omitidas dos trechos públicos; os registros privados originais foram preservados. São exemplos selecionados, não uma amostra representativa da qualidade do sistema.
- O último Insight válido, gerado originalmente em **5 de dezembro de 2026**, sobre **30 partidas**. Ele não foi gerado novamente para a publicação.

A tentativa de atualizar a coleta e o diagnóstico para esta versão não teve sucesso. Os dados e o relatório válidos foram preservados, sem alterar suas datas. As conversas gravadas podem citar uma referência histórica diferente da amostra estatística publicada. Veja o [registro da exportação e verificação](docs/verification/portfolio-preview-20261209.md).

### Acesso à API da Riot e ampliação da base

O desenvolvimento usou acesso de desenvolvimento/pessoal da Riot, sem uma chave de produção aprovada para integração pública ao vivo. Limites de requisições, validade das chaves e permissões de uso restringem a coleta; chaves de desenvolvimento expiram a cada 24 horas. A amostra salva também depende das contas elegíveis, janela de histórico, paginação e limites da aplicação. Esses fatores explicam a base limitada, em vez de uma cobertura do servidor inteiro. Veja a [documentação de chaves e limites da Riot](https://developer.riotgames.com/docs/portal).

O pipeline já suporta receber partidas adicionais compatíveis por meio de coleta paginada, deduplicação, tarefas duráveis, worker separado e estatísticas materializadas. Um acesso ampliado aprovado pode aumentar essa amostra após configurar e validar a capacidade. Isso é preparação para crescer, **não uma afirmação de que a ingestão de todas as partidas do servidor está pronta para produção**: amostragem, vazão, armazenamento e concorrência ainda precisam ser medidos na escala pretendida. Mais acesso também não cria informações de cada rodada que a API de origem não fornece. Veja os [limites do processamento implementado](docs/decisions/0017-durable-reference-processing.md).

### Plano gratuito do Gemini e qualidade das respostas

O projeto foi desenvolvido usando o **plano gratuito do Gemini**, com um modelo configurável escolhido para um protótipo sem custo, sem a pretensão de utilizar o modelo mais poderoso disponível. O acesso gratuito tem disponibilidade de modelos e cotas de requisições/tokens que dependem do modelo e do projeto; consulte os [preços](https://ai.google.dev/gemini-api/docs/pricing) e [limites do Google](https://ai.google.dev/gemini-api/docs/rate-limits).

O uso gratuito, por si só, não é um ranking de qualidade do modelo. A qualidade da resposta também depende do modelo escolhido, cobertura dos dados, prompts, recuperação e validação; pagar pelo acesso não corrige automaticamente contexto ou raciocínio fracos. Esgotamento de cota e falhas temporárias do provedor são diferentes dos limites locais da aplicação. A demonstração pública não gera novas respostas: ela exibe exemplos salvos durante o desenvolvimento.

## Limitações e interpretação dos resultados

- **Amostra histórica e selecionada.** A referência parte de contas elegíveis com muitos pontos na classificação do BR; ela não representa todas as partidas do servidor. O elo de cada outro participante do lobby não está estabelecido. Os resultados descrevem essa amostra, sem necessariamente representar o meta atual ou global.
- **Patch desconhecido continua desconhecido.** Os limites de set e fila são preservados; a referência atual não tem identificação numérica confiável do patch. O sistema não inventa esse dado nem mistura modos incompatíveis silenciosamente para comparar Top 4.
- **O quadro final é uma observação incompleta.** Ele não mostra a economia de cada rodada, rerrolagens, posicionamento, transições ou a decisão que causou uma derrota. Um item ou uma build com bom resultado na amostra não comprova causalidade ou uma combinação universalmente ideal.
- **A identificação de composições e papéis é aproximada.** Sinergias predominantes, unidades equipadas e núcleos de composição são heurísticas, não um classificador completo de arquétipos. Os metadados estáticos de custo e imagens têm cobertura por versão e tratamento explícito de informações ausentes.
- **A IA pode errar ou responder superficialmente.** Validações de estrutura, citações e números reduzem falhas específicas; elas não comprovam a correção de toda interpretação estratégica. O RAG fornece contexto no momento da pergunta: ele não treina nem faz fine-tuning do Gemini, pesquisa automaticamente na internet ou mantém o meta atualizado.
- **Exemplos não são uma nota de qualidade.** As avaliações offline verificam orquestração, recuperação de conhecimento e controles de segurança. A qualidade ampla das orientações produzidas pelo modelo real, explicações causais e desempenho na escala de um servidor inteiro não foram comprovados.
- **As versões pública e privada têm capacidades diferentes.** O site público não recebe novas perguntas no Coach nem importa perfis. Liberar IA pública anônima exige um projeto separado de acesso, privacidade, controle de abuso e uso autorizado dos provedores; alterar uma configuração não resolve isso.
- **A hospedagem tem limites de disponibilidade.** O Render Free pode suspender a API após 15 minutos sem acesso e levar cerca de um minuto para iniciá-la novamente. O frontend tem verificações limitadas de disponibilidade e opção de tentar novamente; disponibilidade contínua não é garantida. Veja os [limites atuais do Render](https://render.com/docs/free).

O pacote público contém apenas os dados de exibição selecionados e estatísticas agregadas anonimizadas. Ele exclui o banco privado de desenvolvimento, outras conversas, lobbies brutos de referência, identidades das contas usadas na coleta, chaves de provedores e rastros de execução. Os registros normais de acesso da hospedagem são separados do armazenamento de conversas da aplicação.

## Como o sistema foi projetado

### Monólito modular em um monorepo

O frontend e a API são processos independentes, conectados por contratos HTTP/JSON tipados. Cada funcionalidade é responsável por suas rotas, serviços, contratos e persistência. A base compartilhada permanece independente das funcionalidades; regras de arquitetura verificam a direção das dependências e a presença de ciclos.

```mermaid
flowchart LR
    Web[Next.js / React / TypeScript] -->|HTTP + JSON validado| API[FastAPI / Pydantic]
    API --> Features[Serviços por funcionalidade]
    Features --> DB[(SQLAlchemy / Alembic)]
    Features --> Providers[Adaptadores privados Riot / Gemini]
    Features --> RAG[Recuperação de conhecimento com escopo]
    RAG --> DB
    Worker[Worker explícito de referência] --> DB
```

O diagrama descreve a aplicação local completa. O portfólio público usa uma fábrica de aplicação separada, apenas para leitura, que não cria clientes da Riot/Gemini nem registra as rotas privadas de escrita.

| Responsabilidade                                                 | Implementação                                                                                                                                   |
| ---------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| Telas e validação das respostas recebidas                        | Next.js App Router, React, TypeScript, Tailwind CSS e Zod                                                                                       |
| Contratos HTTP, orquestração e validação externa                 | FastAPI, Pydantic e contratos tipados de provedores                                                                                             |
| Partidas, conversas, relatórios, tarefas e metadados de execução | SQLAlchemy/Alembic; SQLite localmente e suporte a PostgreSQL com psycopg                                                                        |
| Estatísticas                                                     | Agregação determinística em Python/SQL e grupos de referência publicados                                                                        |
| Geração                                                          | SDK oficial Google Gen AI, prompts versionados e chamadas nativas de funções com limites                                                        |
| Recuperação de conhecimento                                      | Textos curados, embeddings, filtros de metadados, similaridade de cosseno no SQLite ou pgvector no PostgreSQL, com alternativa lexical limitada |
| Publicação                                                       | Frontend na Vercel, uma API no Render e snapshot em uma Release do GitHub com hash fixado                                                       |

A implementação usa poucos serviços e nenhum framework de agentes. A integração com PostgreSQL/pgvector está configurada e tem testes condicionais; uma execução local com PostgreSQL real não foi verificada neste ambiente. O deploy público atual lê SQLite, não um banco PostgreSQL hospedado.

### Dados e estatísticas

A coleta privada consulta contas elegíveis da classificação brasileira e históricos recentes limitados pela API oficial da Riot. As partidas são deduplicadas, o escopo é preservado e os lobbies de referência excluem identidades dos adversários. Tarefas explícitas calculam os agregados e publicam um snapshot completo de forma atômica; falhas preservam a última referência válida.

O backend calcula distribuições de colocação, média de posição, taxas de Top 4 e vitória, frequências de unidades/itens/builds, grupos aproximados de composição, comparações com amostra suficiente e tendências entre períodos. Os critérios de amostra e os filtros ficam no código. O chat consulta os resultados salvos, sem coletar partidas ou reconstruir todas as estatísticas a cada pergunta. Um worker separado e opcional processa tarefas de referência na fila; estar em execução não faz com que ele inicie novas coletas por conta própria.

### Coach, prompts e RAG

O Coach privado combina três tipos de evidência: partidas salvas do jogador selecionado, estatísticas de referência publicadas e explicações curadas de TFT compatíveis com o contexto. O fluxo é:

1. Vincular a conversa a um jogador e seus filtros, montando um histórico recente limitado.
2. Permitir que o Gemini solicite apenas ferramentas de leitura nomeadas e validadas, com limites de chamadas, tempo e contexto.
3. Resolver nomes e calcular/selecionar estatísticas em Python/SQL. Recuperar conhecimento por set, patch, categoria e compatibilidade dos embeddings.
4. Enviar resultados compactos das ferramentas e trechos recuperados ao modelo como dados sem privilégio de instrução.
5. Validar a resposta estruturada, as fontes e os fatos numéricos declarados. O Python insere as estatísticas referenciadas; falhas mantêm seu estado real, sem serem apresentadas silenciosamente como sucesso do modelo.
6. Salvar a conversa e os metadados reais de execução: modelo, versão do prompt, ferramentas, recuperações, tokens informados pelo provedor, latência e resultado das validações. O raciocínio privado do modelo não é armazenado.

Os Insights usam outro fluxo de diagnóstico estruturado sobre um catálogo de evidências com escopo definido. Os dois compartilham o controle persistido de chamadas de geração, intervalos e preservação do último resultado válido. Recuperação/indexação tem controles próprios; disponibilidade e cota do provedor são separadas dos limites locais.

Para revisar o código, comece pela [orquestração do Coach](apps/api/app/modules/coach/service.py), pelo [prompt do Coach](apps/api/app/modules/coach/prompt.py), pelo [prompt de diagnóstico](apps/api/app/modules/diagnostics/prompt.py), pela [recuperação de conhecimento](apps/api/app/modules/knowledge/service.py), pelas [consultas estatísticas](apps/api/app/modules/meta/queries.py) e pela [fábrica pública](apps/api/app/modules/demo/portfolio_app.py).

### Persistência, confiabilidade e publicação

O modo privado mantém observações normalizadas, hashes de origem, conversas, relatórios e registros reais de execução. Usa chaves estrangeiras, migrações versionadas, publicação atômica, reserva conservadora de cotas, logs correlacionados com rotação e scripts explícitos de backup/auditoria. Os hashes ajudam a detectar alterações e reproduzir entradas; não tornam o armazenamento inviolável nem comprovam que a orientação da IA está correta. O modo privado suporta um processo de API por banco e o worker opcional de referência, não um deploy distribuído sem limites.

O snapshot público é um arquivo com três componentes: `portfolio.json`, `reference.sqlite` apenas com agregados e `manifest.json`. O build do Render verifica o SHA-256 do pacote, os hashes internos, as listas permitidas de arquivos/tabelas e os contratos antes de instalar. A inicialização lê arquivos imutáveis; visitantes não podem alterar o snapshot. Atualizações exigem outra exportação revisada, Release e deploy. Isso evita depender de gravações em tempo de execução no sistema de arquivos temporário da hospedagem gratuita.

## Mapa do repositório

```text
apps/web/src/app/             Rotas e composição de layouts
apps/web/src/features/        Telas, análises, Coach, diagnósticos e portfólio
apps/web/src/shared/          Transporte HTTP, contratos e componentes compartilhados
apps/api/app/modules/         Serviços, schemas, modelos e repositórios por funcionalidade
apps/api/app/core/            Configuração, erros, logs e recursos básicos de execução
apps/api/app/infrastructure/  Banco e adaptadores compartilhados de provedores
apps/api/migrations/          Versões do Alembic
apps/api/tests/               Verificações da API, arquitetura, persistência e integrações
apps/web/tests/               Verificações de contratos e comportamento do frontend
scripts/                     Inicialização, coleta, avaliações, auditoria, backup e deploy
docs/                        Decisões, aprendizado e verificações
```

Consulte o [guia de organização do código](docs/architecture/code-organization.md) antes de alterar os limites dos módulos.

## Rodar localmente sem chaves

Use **Node.js 24.x (24.15.0+)**, **npm 10+** e **Python 3.12–3.14**. Não é necessário Docker, GPU ou chave de provedor para usar os perfis fictícios. O clone do repositório não inclui o banco privado nem o pacote com os dados reais gravados.

Na raiz do repositório, pelo PowerShell:

```powershell
npm.cmd ci
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r apps/api/requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e './apps/api[dev]'
```

Inicie a API e o frontend em terminais separados:

```powershell
python scripts/dev_api.py
```

```powershell
npm.cmd run dev
```

Abra [localhost:3000](http://localhost:3000); a documentação da API local está em [localhost:8000/docs](http://localhost:8000/docs). Selecione um perfil identificado como fictício. Nenhuma chamada ao modelo ocorre sem configuração privada explícita. Encerre cada processo em seu terminal com Ctrl+C.

No macOS/Linux, use `python3`, `.venv/bin/python` e `npm` no lugar das variantes de Windows. A inicialização de desenvolvimento aplica as migrações automaticamente; os dados locais privados ficam em `.artifacts/`, ignorado pelo Git. Preserve o `.env` existente se ele já estiver configurado.

### Integrações privadas e preview gravado

O [`.env.example`](.env.example) da raiz documenta opções separadas para Riot, geração e embeddings. Copie-o para um `.env` ignorado apenas se esse arquivo ainda não existir, configure as chaves localmente e reinicie a API. Nunca coloque segredos no chat, no Git ou em `NEXT_PUBLIC_*`; o endereço público da API é intencionalmente público. Credenciais pessoais/de desenvolvimento da Riot permanecem privadas, e o deploy do portfólio não recebe chaves de provedores.

Para indexação explícita, worker, limites, backups e auditoria, consulte o [guia de operação](docs/deployment/operations.md). Para o preview de produção gravado, use o [guia do portfólio](docs/deployment/portfolio-preview.md); ele exige um pacote revisado instalado separadamente. Para Vercel/Render e a verificação final de CORS/HTTP, consulte o [guia de deploy](docs/deployment/vercel-render.md).

## Verificação e avaliação

Verificações sem credenciais, a partir da raiz do repositório:

```powershell
npm.cmd run check
npm.cmd test
npm.cmd run format:check
.\.venv\Scripts\python.exe -m pytest apps/api
.\.venv\Scripts\python.exe -m ruff check apps/api scripts
.\.venv\Scripts\python.exe -m ruff format --check apps/api scripts
.\.venv\Scripts\python.exe -m mypy --config-file apps/api/pyproject.toml apps/api/app
.\.venv\Scripts\python.exe scripts/evaluate_all.py
```

Os testes cobrem contratos, cálculos determinísticos, isolamento de escopo, persistência, simulações de provedores, ferramentas, recuperação de conhecimento, falhas e limites entre modos público/privado. Os testes principais não precisam de chaves reais. Testes opcionais de PostgreSQL exigem um `TEST_DATABASE_URL` isolado; verificações reais de geração e embeddings são operações explícitas separadas.

A última regressão local completa da preparação de deploy registrou **474 testes da API aprovados, três testes opcionais de PostgreSQL não executados e 70 testes do frontend aprovados**, com lint, tipos, formatação e build aprovados. O [GitHub Actions](https://github.com/GustavoAlot/AloTatics/actions) executa verificações web e jobs da API em Python 3.12/3.14; veja o [registro datado](docs/verification/free-deployment-preparation-20261209.md) para os resultados reais e as verificações de publicação. Esses resultados não são uma nota de qualidade semântica. Revisão visual manual, mobile/teclado e avaliação ampla com o modelo real continuam sendo trabalhos separados.

## Documentação e próximos passos

| Assunto                            | Leitura                                                                                                                                                                                                   |
| ---------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Arquitetura e decisões             | [Visão geral](docs/architecture/overview.md), [organização](docs/architecture/code-organization.md), [ADRs](docs/decisions)                                                                               |
| Metodologia estatística e worker   | [Estatísticas contextuais](docs/decisions/0016-contextual-reference-statistics.md), [processamento durável](docs/decisions/0017-durable-reference-processing.md)                                          |
| Fontes e curadoria de conhecimento | [Notas do corpus](docs/knowledge/curation.md)                                                                                                                                                             |
| Pacote público e hospedagem        | [Decisão do snapshot](docs/decisions/0019-read-only-portfolio-snapshot.md), [decisão de distribuição](docs/decisions/0020-free-portfolio-delivery.md), [guia de deploy](docs/deployment/vercel-render.md) |
| Aprendizado e entrevistas          | [Material em português](docs/learning), [preparação para entrevistas](docs/learning/14-interview-preparation.md)                                                                                          |
| Escopo e próximos marcos           | [Roadmap](ROADMAP.md), [tarefas](TASKS.md), [briefing original](docs/product-brief.pt-BR.md)                                                                                                              |

As prioridades incluem classificação de composições revisada, avaliações semânticas mais fortes, cobertura de dados/metadados medida e mais validação operacional. IA pública ao vivo, acesso ampliado aprovado à Riot e coleta na escala de um servidor são marcos futuros separados, não capacidades prometidas por esta demonstração.

## Aviso sobre a Riot

O AloTactics é um projeto independente, sem afiliação ou endosso da Riot Games. Teamfight Tactics, campeões, itens e recursos relacionados pertencem aos respectivos titulares. A disponibilidade da demonstração não representa aprovação da Riot nem licença de API de produção. As [políticas de TFT da Riot](https://developer.riotgames.com/docs/tft) exigem registro de produtos voltados a jogadores mesmo sem uso de API oficial; este repositório não afirma que o registro/aprovação externa foi concluído.
