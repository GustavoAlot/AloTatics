# Preparação para entrevistas — AloTactics

## Conceito recuperado e consulta adequada — slow roll, 09/12/2026

Uma pergunta de slow roll recebeu composições populares de custo quatro. O guia
recuperado não tornava esse ranking apropriado; a resposta automática também
perdia a intenção da pergunta. A correção combinou uma nota conceitual fornecida
pelo proprietário, uma fonte oficial histórica e um filtro determinístico para
candidatos de custo 1–3, três estrelas e itens. Tanques continuam elegíveis.

Arquivos: `meta/schemas.py`, `meta/query_builder.py`, `coach/prompt.py`,
`coach/fallback.py`, `data/knowledge.json` e `test_reroll_reference.py`.
Explique por que enriquecer o RAG não substitui consultar a população correta,
por que um quadro final sugere um plano sem comprová-lo, e por que filtrar uma
lista não pode renumerar referências antigas de fatos. O replay e a busca real
foram verificados separadamente da qualidade de geração do Gemini.

## Dado disponível e resposta rejeitada — custo da Jinx, 08/12/2026

A ferramenta devolveu `cost=4`, mas a camada que inseria números na resposta só
aceitava médias, taxas e contagens. O caso mostra que ter o dado no contexto não
basta: os contratos de saída também precisam representá-lo. A referência de custo
reproduziu a rejeição; a correção incluiu esse campo na validação existente, com
formatação inteira e sem inferir custo a partir de estrelas ou rarity.

Arquivos: `coach/claims.py`, `facts.py`, `fallback.py`, `prompt.py`,
`test_numeric_delivery.py` e `test_meta_semantics.py`. Os testes conferem o fluxo
nativo, custo ausente/inválido, valor divergente e persistência. O replay com dados
salvos confirma a entrega determinística, sem provar a qualidade de uma nova
resposta real do Gemini. Explique essa diferença e por que corrigir o contrato
é preferível a desativar a validação ou fixar “Jinx custa 4” no código.

## Camada semântica prática — 08/12/2026

Uma pergunta como “quem é o segundo carry?” exige uma definição que as médias
sozinhas não dão. A implementação usa uma regra explícita de equipamento, preserva
empates e agrega resultados dos candidatos. O modelo consulta esses resumos; não
calcula estatísticas nem inventa dano causado. Explique a diferença entre essa
heurística, um classificador treinado e telemetria real de combate.

Outro problema concreto: um documento sem embedding fazia a busca inteira usar
somente palavras. O índice parcial agora combina posições dos resultados vetoriais
e lexicais, com deduplicação por documento/conteúdo e os mesmos filtros de escopo.
Não mistura cosine com pontuação lexical nem gera embeddings automaticamente.

Exemplos implementados: `players/item_roles.py`, `meta/contexts.py`,
`knowledge/service.py`, `test_meta_semantics.py` e o teste de índice parcial em
`test_knowledge.py`. A [aula 22](22-practical-semantic-layer.md) propõe experimentos;
a [lista de perguntas](../verification/coach-mvp-questions.md) requer revisão real
das respostas antes de afirmar qualidade conversacional.

Atualize este documento quando uma capacidade for implementada. Respostas sobre LLMs, ferramentas e RAG só devem citar evidências concretas depois das fases correspondentes.

## O que já posso explicar

**Qual é o problema e qual é a etapa atual?**

Queremos transformar partidas concluídas de TFT em aprendizado fundamentado. As Fases 0–4 entregam dados, métricas, diagnóstico, ferramentas e RAG. A Fase 5 acrescenta Lab interno, 30 avaliações offline registradas, cotas de sessão/globais e um candidato de demonstração somente leitura, separado do ambiente pessoal. Publicação, verificações de navegador/hosting e avaliações semânticas amplas continuam gates futuros.

**Por que usar monorepo sem transformar tudo em microserviços?**

Web e API têm responsabilidades e dependências distintas, mas evoluem juntas. `apps/web` e `apps/api` compartilham o versionamento e a documentação. Não há necessidade atual de filas, serviços de ingestão independentes ou orquestração distribuída.

**Como separar demonstração e capacidades reais?**

Cada requisição identifica `demo` ou `riot`, e o perfil persistido mantém essa origem. As fixtures históricas têm rótulos visíveis. A integração real exige configuração privada e nunca substitui dados reais por demo em uma falha. O backend rejeita Riot em produção, além de verificar cliente/Host/origem nas rotas privadas.

**Como lidei com erros sem vazar dados?**

`apps/api/app/main.py` gera IDs de requisição e mensagens estáveis. Os testes em `test_http_boundary.py` provocam uma exceção com valor sensível e verificam que resposta e logs da aplicação não o contêm. Também verificam que parâmetros inválidos não são repetidos na resposta.

**Por que validar uma resposta HTTP no navegador se usamos TypeScript?**

Porque tipos são removidos em execução. `apps/web/src/features/activity/api.ts` recebe `unknown` e utiliza os schemas Zod de `contracts.ts` para validar saúde, perfis, partidas e métricas. Dados reais salvos e fixtures passaram por esses contratos. A mesma disciplina será necessária em saídas de modelos, mas formato válido não comprova fundamentação.

**O que significa “testado”?**

Significa que comandos foram executados e observações registradas. Os resultados atuais estão em `docs/verification/phase-2.md`. Houve uma inferência real autorizada com dados fictícios e um cache hit. Isso não é um benchmark de coaching. Um workflow criado não é um workflow executado; HTTP 200 não comprova qualidade visual ou interação. PostgreSQL segue como skip local por falta de servidor.

**Por que as estatísticas não usam um LLM?**

`modules/analytics/service.py` calcula as fórmulas exatas, com denominadores e filtros explícitos. `[1, 4, 5, 8]` resulta em média 4,5, Top 4 50% e vitória 25%; `test_performance.py` verifica isso. Um modelo poderá interpretar os resultados depois, sem substituir a aritmética.

**Como evitar conclusões misturando modos e patches?**

O dashboard usa uma fila padrão de TFT e um set por vez. O agrupamento de trait inclui set/patch/fila na chave; não promete classificar uma composição inteira. A comparação expõe os tamanhos de ambas as janelas e alerta sobre patches diferentes e causalidade.

**Como a sincronização é incremental e segura?**

`modules/players/service.py` verifica IDs já persistidos e busca somente detalhes novos. O lote completo é validado antes da transação. A chave `(player_id, match_id)` evita duplicação, e uma falha parcial preserva o estado anterior. Um teste provoca falha no segundo detalhe e verifica que o primeiro não foi publicado como lote completo.

**Como validamos o diagnóstico do modelo?**

`infrastructure/gemini.py` envia o schema de `Diagnosis` ao SDK. Depois, `modules/diagnostics/validation.py` valida o texto com Pydantic, rejeita URLs e referências inexistentes e reduz confiança acima do teto da amostra. Zod valida novamente a fronteira HTTP. Isso resolve formato e certas referências inválidas, mas não garante toda a semântica; o usuário vê as evidências.

**Como limitamos contexto e consumo?**

`modules/diagnostics/context.py` envia métricas/grupos limitados e no máximo três observações finais, sem identificação direta. O serviço faz uma chamada por solicitação, com timeout e saída limitada. `ExecutionRepository` persiste reservas nas últimas 24 horas e cooldown; o cache inclui prompt/schema/modelo/contexto. Erros também consomem uma reserva conservadora; não há retries invisíveis.

**O diagnóstico é um agente?**

O diagnóstico não: seu fluxo é fixo, com uma inferência. O Coach da Fase 3 demonstra um agente pequeno: o modelo escolhe consultas, recebe resultados e decide quando responder. `modules/coach/service.py` limita esse ciclo a três chamadas ao modelo e quatro consultas por padrão. Não há autonomia em segundo plano, controle de jogo ou vários agentes.

**Como o modelo usa ferramentas sem ganhar acesso arbitrário ao backend?**

`modules/coach/tools.py` declara um registro fechado; os argumentos não contêm perfil, SQL, função Python ou URL. O backend injeta um dashboard autorizado e valida os argumentos. Os testes pedem SQL e outro jogador e recebem erros seguros. `finish_coaching` é um contrato terminal: as referências precisam vir de consultas bem-sucedidas do turno atual.

**Como gerenciamos memória e envios repetidos?**

O banco guarda todos os turnos dentro do limite, mas o contexto inclui no máximo quatro pares bem-sucedidos recentes, com poda dos mais antigos por tamanho. Um UUID por envio permite consultar o mesmo resultado depois de timeout sem outra inferência. Testes reiniciam a aplicação e recuperam o histórico; turnos interrompidos viram falhas, sem replay automático.

**Como evitamos misturar jogadores ao trocar de perfil no chat?**

Cada conversa tem um `player_id` persistido. O repositório rejeita a leitura por outro perfil, e as ferramentas recebem o dashboard daquele jogador pelo servidor. O modelo não escolhe a conta e não precisa receber o Riot ID para consultar suas estatísticas.

Na interface, o Coach mostra o jogador da conversa e usa `key={selected.id}` para recriar a sessão quando o perfil muda. O rascunho é limpo; os controles de montagem e cancelamento impedem que carregamentos ou respostas atrasadas da conta anterior apareçam na nova. Os três casos de troca em `apps/web/tests/coach-flow.test.tsx` verificam esse comportamento, incluindo os IDs enviados à API. A verificação de propriedade no backend continua necessária: separar estado React não é autorização.

**Como demonstro dados reais sem publicar meu ambiente privado?**

O portfólio usa uma exportação explícita de campos permitidos, com um perfil selecionado, IDs públicos próprios, respostas gravadas e uma referência de agregados. A factory pública não carrega provedores nem registra rotas privadas. Um manifesto verifica alterações acidentais, mas não é uma assinatura ou avaliação da qualidade do modelo. `test_portfolio.py` verifica os dados excluídos, os originais preservados e as tentativas de escrita/acesso indevido. Um problema concreto foi distinguir SQLite `mode=ro` para exportar o banco ativo de `immutable=1` para servir o arquivo fechado: ignorar o WAL do primeiro poderia perder dados confirmados na cópia. Veja a [aula 11](11-public-demo-and-llmops.md).

**Como preparo uma hospedagem gratuita sem prometer disponibilidade constante?**

O build instala uma Release pública conferida por SHA-256; o servidor só lê essa versão e não depende de gravações no disco efêmero. A interface tem uma espera de prontidão limitada a 90 segundos para o plano gratuito acordar, com cancelamento e tentativa manual. Os testes repetem apenas GETs de saúde e impedem carregar perfis quando a configuração é privada. A revisão também encontrou a diferença entre a conta da integração de outra aplicação e a conta do Git local: confirmar o destino e preservar commits por responsabilidade evita enviar o código ao lugar errado. O pacote real passou de uma referência de 269 MiB para um ZIP de cerca de 30 MiB. A [aula 23](23-publicacao-gratuita.md) distingue esses resultados locais do deploy efetivo.

**O que as avaliações atuais comprovam?**

`scripts/eval_coach.py` executa dez cenários com chamadas nativas predeterminadas, dados demo e ferramentas reais. Verifica números determinísticos, contratos, escopo, referências e parada. Não mede se o modelo real escolhe bem as ferramentas, se toda frase está correta ou se toda injeção será resistida. A validação real de demo é uma evidência funcional separada.

**O que registramos de observabilidade agora?**

Modelo solicitado/retornado, prompt ID/versão, status, código de erro seguro, duração e uso informado. Valores ausentes permanecem nulos; não estimamos cobranças. A tela mostra dados da execução, sem fingir uma cadeia de raciocínio privada. O Lab completo e avaliações amplas ficam para depois.

**Como implementamos RAG sem mandar toda a base ao modelo?**

`modules/knowledge/service.py` aplica filtros de categoria/set/patch, gera o vetor da consulta e recupera até três trechos compatíveis. `search_knowledge` devolve esses trechos ao Coach. A resposta usa IDs, e o backend anexa apenas fontes realmente recuperadas. O modelo não escolhe uma URL arbitrária para parecer fundamentado.

**Como evitamos usar uma nota do patch errado ou vetores incompatíveis?**

O documento de patch exige tanto set quanto patch explícitos e iguais; a compatibilidade acontece antes do ranking. O repositório também filtra modelo, dimensão, versão de chunking e hash completo de conteúdo/metadados. Testes trocam set, patch, modelo, dimensão e texto e confirmam a exclusão.

**O que está comprovado sobre busca vetorial?**

Geramos embeddings reais de cinco notas autorais/públicas e consultas fixas. Oito casos passaram ao vivo e no replay offline com os vetores gravados. SQLite fez a busca exata. A implementação PostgreSQL/pgvector e seu teste estão preparados, mas o teste foi ignorado localmente pela ausência de servidor. Isso não comprova desempenho em uma base grande.

**Por que RAG não é fine-tuning?**

Não alteramos pesos. Curamos conteúdo, geramos representações e selecionamos contexto em tempo de consulta. É apropriado quando precisamos de fontes/escopo atualizáveis e referências auditáveis. Ainda precisamos avaliar interpretação do modelo: recuperar um trecho correto não garante uma frase correta.

## Problemas reais encontrados e decisões

**Como o Lab evita inventar observabilidade?**

`modules/activity/repository.py` lê execuções reais já persistidas e agrega traces sem texto privado. Tokens ausentes continuam ausentes. Consultas de cache não criam outra chamada. `evaluate_all.py --save` grava o resultado real de cada caso; o teste inclui uma suíte intencionalmente falha e verifica que não vira aprovação automática.

**Por que quota de sessão não libera IA pública com segurança?**

O UUID do navegador é anônimo e resetável. Ele complementa a cota global persistida, mas não comprova identidade ou autorização. A produção desta fase bloqueia inferência ao vivo. Identidade, quotas coordenadas e decisões de público/política seriam necessárias para um próximo escopo.

**Como preparamos uma demonstração sem vazar o banco pessoal?**

Criamos um banco novo de fixtures, rejeitamos produção com chaves/flags ao vivo ou atividade privada, mantivemos endpoints internos bloqueados e mostramos um exemplo real gravado com aviso explícito. O empacotador usa allowlist/hashes e não inclui `.env`, banco pessoal ou `.git`. A publicação não foi executada.

**O que os 30 casos verificam?**

Dez replays de ferramentas, oito casos de recuperação com vetores reais gravados e doze casos controlados de contrato/HTTP. A contagem não é uma taxa de qualidade do Gemini nem prova ampla de resistência a injeção. A revisão manual, testes reais de modelo e testes de hosting/navegador respondem perguntas diferentes.

| Problema observado | Evidência e resolução | Discussão útil |
| --- | --- | --- |
| Docker e uv ausentes | Inspeção do ambiente; venv/pip e dois processos locais; persistência/containers adiados | Distinguir dependências necessárias de preferências de tooling |
| Rede restrita na instalação | Consulta npm inicialmente retornou EACCES; acesso autorizado aos registros permitiu instalar dependências locais | Tratar limitação do ambiente sem inventar versões ou resultados |
| ESLint 9 fora de suporte | npm emitiu aviso; atualizamos para ESLint estável suportado e executamos lint | Verificar compatibilidade em vez de copiar um scaffold antigo |
| Starlette depreciou o fallback HTTPX | Primeiro pytest passou com aviso; código oficial confirmou preferência por HTTPX2; dependência de testes atualizada | Ler o contrato atual da biblioteca e corrigir a causa do aviso |
| Navegador indisponível nesta sessão | Runtime retornou ausência de navegador e lista vazia; checks HTTP executáveis foram preparados; QA visual fica explicitamente pendente | Comunicar limites de evidência sem confundir tipos de teste |
| Literais inteiros em parâmetros de query | O teste de filtro retornou 422 para `?limit=20`; usamos conversão numérica de Query com validação explícita das escolhas | Testar a fronteira HTTP real, não apenas chamar funções Python |
| Riot ID inicial não encontrado | A API retornou 404; o proprietário corrigiu o ID e a sincronização oficial passou | Não inventar dados de fallback nem afirmar que a chave expirou diante de qualquer erro |
| Roteamento regional e de plataforma | Conta/partidas usam `americas`; o contrato oficial de liga verificou `/by-puuid` em `br1` | Conferir endpoints atuais e não copiar uma rota antiga por memória |
| Docker/PostgreSQL indisponíveis localmente | SQLite portátil com Alembic, DDL PostgreSQL compilada e teste real opcional/CI configurado | Separar compatibilidade de projeto de validação efetivamente executada |
| SDK com retries padrão | A descrição do SDK instalado informa cinco tentativas por padrão; configuramos uma e o teste de transporte verifica uma única requisição em falhas | Controlar consumo no adapter, não apenas num contador externo |
| JSON válido com referência inventada | Um retorno de teste usa `invented.round_economy`; o validador rejeita e preserva o relatório anterior | Diferenciar sintaxe, referência e verdade factual |
| Uso ausente/truncamento | Testes mantêm tokens não informados como null e registram consumo fornecido em MAX_TOKENS sem publicar texto parcial | Honestidade dos metadados e tratamento de falha generativa |
| Configuração inválida pode exibir input sensível | `hide_input_in_errors` e testes de serialização/repr evitam valores de configuração em mensagens normais de validação | Proteger segredos também em caminhos de erro |
| Consulta real funcionou, mas o resultado voltou com role incorreta | A segunda chamada foi recusada; generateContent passou a receber resultado de função como `user`, preservando IDs/assinaturas; um teste de transporte cobre o ciclo | Validar o protocolo real, inclusive quando um exemplo de SDK diverge do serviço |
| Exercício pedia informação não disponível | Revisão manual de respostas demo encontrou ouro por rodada e custo de unidades; o prompt passou a restringir exercícios aos dados visíveis, com aviso na interface | Schema válido e números corretos não garantem uma recomendação executável |
| Várias inferências para uma pergunta | Cada etapa reserva a mesma cota global de Insights; testes verificam cooldown, orçamento, parada e reenvio idempotente | Medir chamadas reais, não apenas cliques ou mensagens |
| SDK agrupou os textos do lote | O transporte mostrou uma única entrada para uma lista de strings; usamos um Content por trecho e validamos a cardinalidade retornada | Testar a serialização real do SDK antes de confiar na abstração |
| Similaridade poderia recuperar outro patch | Set/patch/categoria são filtrados antes do cosseno; oito casos incluem três exclusões por escopo | Separar elegibilidade determinística de proximidade semântica |
| Avaliar busca sem gastar quota em CI | Gravamos vetores reais somente de textos autorais/públicos e consultas fixas, com modelo e hashes; replay reproduz ranking/filtros offline | Distinguir fixtures gravados de vetores simulados e de benchmarks amplos |
| Importar o módulo criava configuração antes de receber parâmetros | Usamos factories explícitas, com alias compatível; o launcher público passa credenciais vazias sem dotenv | Evitar efeitos colaterais e mistura de ambientes na inicialização |
| Tela técnica parecia um recurso para jogadores | A revisão de UX retirou Lab/configurações da aplicação, unificou a busca de perfis e ocultou evidências/metadados. APIs locais e registros persistidos continuam disponíveis; `scripts/smoke.py` verifica as rotas e o cabeçalho único | Separar apresentação para jogadores de observabilidade, preservando validação e rastreabilidade no backend |
| Preparar hospedagem podia copiar atividade pessoal | Banco novo de fixtures, validação de conteúdo no startup e arquivo-fonte por allowlist/hash | Separar preparação verificável de autorização para publicação |
| Reiniciar o launcher não encerrou todos os workers antigos | A investigação de 04/12 encontrou uma árvore anterior e um worker órfão ainda atendendo na porta 8000. Encerramos apenas processos confirmados do projeto e validamos uma geração real com a demo; o SDK passou a registrar tipos/códigos de erro sem mensagens privadas | Identificar qual processo atende a requisição; saúde HTTP e leitura de metadados do modelo não comprovam geração. Testes de transporte cobrem privacidade dos logs e ausência de retries |
| Testes verdes não cobriam invariantes de persistência | A revisão de 04/12 reproduziu FK desativada, sucesso sem relatório e diagnóstico cancelado ainda running. O hardening habilitou FK por conexão, publicação atômica e recuperação/cancelamento; `test_hardening.py` reproduz falhas e verifica relatório anterior/quota | Distinguir estado atual válido de garantia estrutural e testar a falha entre commits |
| Novas partidas impediam identificar as entradas de um relatório antigo | Manifesto privado fixa IDs/hashes das duas janelas, código e contrato; auditoria recalcula métricas após importação e detecta adulteração em teste | Separar rastreabilidade, detecção de mudanças e qualidade semântica; não inventar proveniência histórica |
| Lock em memória não coordena processos | `core/runtime.py` recusa outra API no mesmo banco; teste com subprocesso verifica bloqueio/liberação | Assumir explicitamente uma instância até existir necessidade de coordenação distribuída |
| Ter arquivo de backup não comprovava recuperação | Ferramenta de backup online com manifesto e restauração em caminho novo; drill real preservou esquema/contagens/integridade | Explicar limites de cópia no mesmo disco, retenção e PostgreSQL ainda não testado |
| Busca de perfis não tinha regressão de comportamento | 17 casos Vitest/jsdom cobrem seleção, deduplicação, teclado, bloqueio, busca explícita e rótulos; CI inclui `npm test` | Diferenciar teste de componente de navegador real, visual e E2E |

Para aprofundar transações, cancelamento, origem e operação com exemplos implementados, leia [integridade e auditoria](12-reliability-and-audit.md). O produto segue sem login/signup; o candidato público é read-only, e uma futura inferência pública anônima exige outro escopo de controle de acesso/abuso e políticas.

**Como evoluímos a organização para manutenção por funcionalidade?**

Agrupamos router/service/repository/schemas/models e prompt/tools no módulo que é dono do comportamento. O frontend reúne view/API/contrato/estilo por funcionalidade. `generation` passou a cuidar da cota compartilhada, sem acoplar o Coach à persistência de diagnóstico. Política HTTP ficou fora dos routers específicos; modelos permanecem no mesmo metadata/banco para preservar transações. Os testes de arquitetura e o lint verificam direção/ciclos, e o OpenAPI antes/depois ficou idêntico. Leia [monólito modular](13-modular-monolith.md) e [mapa de código](../architecture/code-organization.md).

**Por que essa mudança não virou microsserviços?**

A necessidade era localizar, entender e alterar responsabilidades com segurança. Mantivemos um processo de API por banco e transações locais. Distribuir os módulos acrescentaria coordenação, rede e persistência sem uma necessidade de carga/deploy independente demonstrada. Os limites de operação continuam explícitos.

**Como adicionamos imagens sem contaminar os dados auditáveis?**

Mantivemos IDs e snapshots canônicos. `features/game-assets` relaciona esses IDs a metadados oficiais Data Dragon por set/versão, com nomes em português, hashes e origem documentada. O pipeline Python valida catálogos públicos; a UI carrega o catálogo necessário e usa o otimizador Next com domínio/caminhos restritos. O componente conserva nomes e estrelas reais e cai para texto quando o asset falta. Nenhuma imagem, nome localizado ou custo do catálogo entra nas métricas ou no contexto do Gemini. Testes cobrem mudança de escopo, formatos antigos/novos, falha de imagem e as três telas; QA de navegador real permanece pendente.

**Como corrigimos uma informação técnica inválida sem adulterar os dados?**

Algumas partidas guardavam `TFT Unreal Version ?.?.?.?` como fallback de patch porque o cliente não informou um número. `displayPatch`, na apresentação compartilhada, omite esse rótulo da interface; não deduz versão por data/asset nem reescreve os snapshots. Testes verificam as três telas, valores canônicos enviados nos filtros e uma seleção desconhecida já existente. A tipografia e a hierarquia visual foram revistas separadamente das regras e cálculos; o [registro de verificação](../verification/readability.md) mantém explícita a falta de QA visual em navegador real.

**Como ampliamos o RAG com transcrições sem transformar dicas em fatos pessoais?**

Condensamos três arquivos em 15 notas com temas, timestamps e ressalvas, preservando os cinco documentos iniciais. A referência interna abre o texto realmente curado; não inventamos link ou patch. `provided_summary` distingue guias não validados como meta atual. O filtro exige set compatível e preserva o patch exato quando o documento realmente depende dele. A menção ao PBE em um exemplo econômico não cria uma restrição artificial para o live; seus números continuam contextualizados. O Coach pode consultar fundamentos ou estratégia, mas não deduz rerolls, economia ou transições do jogador a partir do quadro final. Os 19 casos de recuperação usam vetores Gemini reais gravados e verificam hashes e composição da base; não são uma pontuação de qualidade das respostas. Um teste encontrou que persistir `category=None` violava o contrato dos argumentos; `exclude_none=True` corrigiu isso, com regressão pelo loop nativo e citações reais. Consulte [curadoria](../knowledge/curation.md).

**Como restringimos exercícios e avaliamos qualidade além do JSON?**

`analytics/study.py` define tarefas executáveis com dados presentes. Os drafts do diagnóstico e do Coach escolhem IDs; o backend valida a disponibilidade e fornece o texto. Leitores históricos continuam aceitando respostas antigas. Uma revisão real por agente identificou um exercício impossível em uma resposta demo anterior; os testes novos rejeitam tarefas livres e IDs incompatíveis. Há dez perguntas e uma rubrica explícita de relevância, fundamentação, especificidade, utilidade e incerteza. `review_answer.py` liga cada avaliação a hashes de resposta/pergunta/contexto e não inventa notas. Os 19 novos casos backend verificam contratos, escopo, cache, contexto e cancelamento; uma nova rodada real do Gemini e avaliação semântica ampla continuam pendentes. Veja a [lição](15-coaching-quality.md).

## Worker, evidência preservada e limites medidos — 08/12/2026

Implementei uma fila SQL persistida para pedidos explícitos de coleta/reprocessamento e um worker separado da API. O worker possui uma lease própria, assume um trabalho por vez, registra heartbeat e confere a posse/pausa antes de avançar. Ao reiniciar, pausa trabalhos interrompidos e preserva reservas; não repete chamadas externas automaticamente. API e worker compartilham o ritmo de consultas Riot no banco, mas isso não torna as cotas de IA distribuídas nem libera múltiplas APIs.

O cálculo agora lê fontes por páginas e acumula histogramas/momentos em um banco temporário, com limites de linhas, tempo e memória de cache. Publicação em preparação mantém resultados incompletos fora das consultas. Fontes associadas à referência não podem ser apagadas pela limpeza normal. A migração mantém os dados originais; o teste em uma cópia real comparou os 147.511 grupos/janelas e os valores anteriores das 21 tabelas.

Dois defeitos concretos foram corrigidos: diferenças com/sem unidade eram expostas mesmo com um lado quase vazio, e nomes comuns tinham resoluções distintas entre ferramentas. Agora há suporte mínimo simétrico, estados de insuficiência e um resolvedor compartilhado. Um turno também fixa a referência para não comparar silenciosamente duas bases diferentes se houver publicação durante a conversa.

A IA declara alguns números com ferramenta, snapshot, grupo, janela e métrica. O backend confere esses valores. Isso é diferente de provar que o texto inteiro é verdadeiro ou estrategicamente bom: temos casos de revisão semântica, mas não inventamos uma nota de qualidade sem avaliar respostas reais. O schema dessa conferência só entra depois de consultar meta, para não consumir contexto de perguntas sem estatísticas.

Medi 1.000 e 10.000 partidas fictícias com catálogo pequeno: cerca de 7 e 72 segundos, com pico próximo de 104 MiB. A quantidade de grupos ficou constante; portanto, não afirmo que o servidor inteiro cabe nesse tempo/memória. No banco real em uso, um cálculo atingiu o limite de 60 segundos e pausou preservando a referência anterior; o prazo local foi ajustado para 120 segundos. Essa é uma decisão baseada em falha observada, sem ampliar cotas de provedores. PostgreSQL real e uma chave de maior capacidade ainda precisam de validação própria.

Arquivos e exercícios: [lição 21](21-processamento-duravel.md), [ADR 0017](../decisions/0017-durable-reference-processing.md), [resultados](../verification/durable-reference-processing.md).

## Uma validação correta também pode produzir uma experiência ruim — 08/12/2026

Uma resposta real foi rejeitada por divergência de declaração numérica, embora a consulta de builds tivesse retornado dados. Não atribuí a causa exata a arredondamento porque o registro original não identificava o campo divergente. A correção removeu a necessidade de a IA copiar hashes/valores: o modelo referencia um fato curto, o backend escreve o número e persiste a referência canônica. A nova rejeição registra motivos seguros como grupo ausente, janela incompatível ou valor divergente, sem salvar texto privado ou raciocínio do modelo nos logs.

Também acrescentei um caminho limitado para apresentar os resultados verificados da última consulta quando apenas a validação numérica da interpretação falha. O texto rejeitado é descartado; a origem do retorno e a falha de geração ficam registradas separadamente. Não há nova chamada, reembolso de cota ou maquiagem de sucesso do Gemini. Testes impedem usar uma consulta anterior se a mais recente não tem dados e impedem substituir uma revisão pessoal explicitamente pedida. Veja [verificação](../verification/numeric-answer-delivery.md).

## Perguntas para fases futuras

Ainda sem respostas atribuídas ao código atual: como calibrar chunks/top-k/limiar em um corpus grande; como validar pgvector num servidor real e sob carga; quando LangGraph ou MCP se justificam; como avaliar fundamentação e prompt injection de forma ampla/calibrada.

Ao implementar, registre o arquivo e o teste que sustentam cada resposta. Não apresente o posicionamento profissional completo de “plataforma com agentes e RAG” como entregue antes disso.


## Cache e recuperação local quando embeddings falham

**Problema real:** a cota de embeddings estava esgotada, apesar de existirem textos aprovados locais. O fallback lexical reutiliza os mesmos chunks e filtros, identifica seu método e não simula similaridade de cosseno. Uma análise real de Insights usou esse caminho. O cache passou a unir apenas NFC, maiúsculas/minúsculas e espaços, preservando diferenças de acentos/números e a expiração original de uma chave antiga.

**Outro problema real:** o prompt informava catálogo de exercícios vazio, mas o schema ainda anunciava os IDs. Um teste real foi rejeitado por esse motivo. O schema agora reflete as opções do turno; a rejeição do backend continua independente. Uma nova resposta real de slow roll trouxe a fonte sem exercício não solicitado.

**Como defender:** explique por que correspondência lexical também serve a RAG, como distinguir seu score de cosseno, por que não renovar TTL na migração e por que restringir o schema reduz falhas sem substituir validação. Os 47 casos offline separam 20 documentos com vetores reais gravados de 21 documentos lexicais; não afirmam qualidade semântica geral. Uma comparação explícita de respostas é revisão de agente, não benchmark nem experimento controlado com o mesmo contexto.

Arquivos: `knowledge/queries.py`, `knowledge/lexical.py`, `knowledge/service.py`, `analytics/observations.py`, `coach/tools.py` e `test_retrieval_resilience.py`. Veja [ADR 0011](../decisions/0011-resilient-curated-retrieval.md), [aula 16](16-retrieval-resilience.md) e [verificação](../verification/retrieval-resilience.md).


## Referências recusadas e feedback de limite no Coach

O dono encontrou respostas recusadas após consultas bem-sucedidas e uma mensagem de diagnóstico dentro do chat. Os argumentos inválidos antigos não estavam salvos; não foi possível atribuir uma causa exata. O contrato passou a anunciar apenas as referências realmente disponíveis por etapa, excluindo buscas vazias e separando consulta de trecho. O backend continua rejeitando inconsistências, e o log só guarda uma categoria segura. Cada etapa registra seu contexto/schema real.

O intervalo compartilhado continuou ativo. Um prazo UTC persistido agora permite contagem regressiva, preservação da pergunta e desbloqueio sem reenvio automático. Saber a diferença entre nova tentativa deliberada e verificação do mesmo UUID evita duplicar consumo após uma falha de rede.

Perguntas: por que uma ferramenta executada com sucesso pode não produzir evidência? Por que enum no schema não substitui validação? Como evitar que um reload reinicie um prazo? Por que uma chamada real interrompida por cota não comprova a qualidade da resposta final? Resultados: 227 testes de backend, 45 de frontend e 47 casos offline. O novo teste real só concluiu consultas antes do limite da sessão; não é apresentado como sucesso final. Veja [verificação](../verification/coach-references-and-cooldown.md).


## Recorte correto e cobertura por partida — 07/12/2026

Uma resposta podia citar fontes válidas e mesmo assim trocar cinco partidas pelo histórico inteiro. O fluxo agora extrai um recorte explícito e temporário, calcula estatísticas em Python e consulta os quadros em um lote. O contrato exige uma nota por índice, sem repetição, e um resumo calculado pelo backend; os filtros da conversa continuam iguais para a próxima pergunta. A allowlist nativa fica declarada e os nomes elegíveis controlam a escolha do próximo passo.

O teste real na demo retornou exatamente cinco partidas e cinco observações usando uma ferramenta e duas chamadas de modelo. A avaliação do agente ainda marcou repetição e uma ressalva de omissão ausente: cobertura e grounding não provam qualidade semântica. Testes atuais: 253 backend, 47 frontend e 55 casos offline, com PostgreSQL opcional não executado.

Explique em entrevista por que um recorte precisa ser imposto aos dados, por que cinco chamadas individuais seriam inadequadas ao orçamento e por que verificar os índices é diferente de avaliar o conteúdo de cada frase. Arquivos: `coach/window.py`, `analytics/recent.py`, `coach/tools.py`, `coach/service.py` e `test_recent_coach.py`. Veja [ADR 0012](../decisions/0012-scoped-recent-match-coaching.md), [aula 17](17-scoped-coaching.md) e [verificação](../verification/recent-match-window.md).


## Relevância da conversa e avaliação semântica — 07/12/2026

Uma resposta validada tecnicamente não respondeu se as composições eram do meta. O contrato obrigava cinco notas sempre que a ferramenta de lote era consultada, inclusive na reformulação. O modelo também chamou segundo lugar de vitória e atribuiu custos não fornecidos. A correção separou consulta de evidência e formato solicitado, informou a cobertura real de referências e colocou a resposta direta antes do resumo opcional.

Os cinco novos testes e o replay verificam o comportamento do contrato. A leitura explícita das saídas reais da demo avaliou relevância, grounding, especificidade e incerteza, registrando também falhas restantes. Isso é diferente de dizer que um teste de JSON mede a qualidade estratégica do modelo. Não houve comparação controlada entre modelos nem replay dos dados pessoais ao Google. Arquivos: `coach/prompt.py`, `coach/window.py`, `coach/service.py`, `analytics/recent.py` e `test_conversational_coach.py`. Veja [verificação](../verification/conversational-coach.md).

## Cota, contexto e informação preservada — 07/12/2026

Um usuário perguntou se tinha acabado a cota: o banco mostrava 9/20 chamadas na sessão e 15/100 no total. O erro real era `coach_context_limit`, depois de duas chamadas bem-sucedidas e de consultar partidas e textos. O código agora retira avisos de escopo duplicados antes de omitir memória opcional antiga. A pergunta e as evidências atuais continuam completas; o banco preserva os resultados originais e os hashes registram o conteúdo efetivamente enviado. A sequência controlada passa no mesmo orçamento de três chamadas, sem elevar os limites nem reenviar dados pessoais.

Defenda a diferença entre cota de requisições, limite de contexto, limite de saída e falha 503 do provedor. Explique por que a otimização precisa preservar trechos completos, referências e IDs/assinaturas das chamadas nativas, e por que o sucesso de um replay não comprova disponibilidade do Google ou qualidade estratégica. Arquivos: `coach/service.py`, `coach/prompt.py` e `test_coach_context.py`. Veja [verificação](../verification/coach-context-budget.md).

## Estatísticas observadas e privacidade — 07/12/2026

O proprietário autorizou incluir os quadros dos adversários, sem identificadores. A normalização passou a produzir um DTO de lobby separado do histórico pessoal; o banco deduplica por partida/origem e grava o lote com ranking real em uma transação. Snapshots antigos e hashes continuam iguais, inclusive após buscar novamente uma partida para obter o lobby. Retenção limita volume e exposição sem apagar conversas ou histórico pessoal.

Um problema real de contagem seria considerar duas cópias da mesma unidade como duas vitórias: o teste usa uma vitória e um oitavo lugar, preserva três unidades observadas, mas calcula duas partidas e 50% de vitória. Outro caso distingue um lobby de oito resultados correlacionados. Grupos separam set, versão e fila; um catálogo oficial só fornece custo explícito em patches conhecidos. O modelo interpreta agregados calculados, sem transformar correlação em erro comprovado ou meta global.

Foi validada a coleta real de dez lobbies (80 quadros) com a chave privada existente, sem chamada ao Gemini. A leitura do ranking não produziu snapshot utilizável, portanto nenhum LP foi inventado. O código passou em 277 testes de API, 51 de frontend e 55 casos offline; isso não demonstra a qualidade estratégica de todas as próximas respostas.

Explique a diferença entre remover identificadores e garantir anonimização irreversível, entre um digest auditável e uma fonte preservada para sempre, entre histórico pessoal e amostra enviesada de lobbies, e entre RAG conceitual e dados estruturados. Arquivos: `players/observations.py`, `players/providers/normalize.py`, `analytics/patterns.py`, `players/catalog.py`, `coach/tools.py` e `test_observed_patterns.py`. Veja [aula 18](18-observed-patterns.md).
## Investigar 503 sem inventar uma causa — 07/12/2026

O app agora permite checks explícitos de texto próprio/demo, fora do Lab de leitura. Eles compartilham cliente SDK, lock, quota persistida e cooldown com o diagnóstico. O transporte simulado verifica o contrato e os logs só registram categorias finitas. Nos testes reais houve sucesso e 503 com diferentes tamanhos/formatos; o schema original funcionou depois, mas a última análise normal continuou falhando. Não foi feita uma alteração especulativa de modelo, schema ou validação.

Explique por que uma resposta HTTP do provedor não resolve sozinha a investigação causal, por que testes sequenciais e reinícios limitam a comparação, e por que restaurar uma configuração não significa devolver consumo. O aumento temporário de 20 para 30 foi autorizado, dez chamadas adicionais foram reservadas e o limite original voltou a 20. Arquivos: `api/provider_check.py`, `activity/provider_check.py`, `generation/ports.py`, `infrastructure/gemini.py`, `test_provider_check.py` e `test_gemini_sdk.py`. Veja [verificação](../verification/gemini-controlled-checks.md).
## Contrato HTTP e uma verificação que deixou passar o erro — 09/12/2026

O site publicado abria o Coach gravado, mas a visão geral e o histórico ficavam
vazios com HTTP 422. A consulta sem parâmetros retornava 20 partidas; a mesma
consulta com `?limit=20&queue_id=1100` falhava. O frontend enviava esses filtros
em toda requisição, enquanto o teste de deploy verificava apenas os valores
padrão omitidos e o HTTP das páginas HTML.

Parâmetros de URL chegam como texto. A rota pública usava `Literal` numérico,
que validava o texto contra os inteiros sem a conversão necessária. A correção
recebe inteiros e depois aplica uma lista explícita de limites e filas aceitos,
mantendo a validação e o isolamento do perfil. O teste HTTP foi escrito antes
da correção e reproduziu o 422; depois passou para os valores suportados e
continuou rejeitando entradas inválidas. O verificador de deploy também passou
a usar os filtros reais e a abrir um detalhe retornado pelo histórico.

Perguntas de entrevista: por que um endpoint funcionar sem parâmetros não prova
que o frontend funciona? Qual a diferença entre carregar HTML e executar suas
requisições JavaScript? Como corrigir a conversão sem aceitar filtros arbitrários?
Por que um teste com mocks pode deixar passar um erro de integração? Arquivos:
`demo/portfolio_app.py`, `test_portfolio.py`, `analytics/api.ts` e
`scripts/verify_portfolio_deployment.py`. Veja a
[reprodução e os limites da verificação](../verification/portfolio-query-filters-20261209.md).

## Referência de alto elo e resultados materializados — 07/12/2026

O proprietário pediu uma amostra de até mil partidas recentes do alto elo, em vez de recalcular tudo no chat. A implementação separa seleção por PDL, aquisição com checkpoint, quadros sem identidades e publicação transacional de resumos. O Coach consulta contadores já salvos por SQL; não usa embeddings para calcular estatísticas nem envia todos os tabuleiros ao Gemini.

Um problema real foi o ranking Desafiante vazio e sem `queue`: uma resposta vazia válida não deveria ser confundida com lista populada de outra fila. Outro problema importante reproduzido foi o cursor avançar em memória antes de uma gravação que falhou; salvar esse cursor no `finally` perderia a aquisição. O teste agora exige manter o cursor e as reservas corretos na retomada. O alvo de mil não vira uma contagem fictícia quando a seleção/janela fornece menos jogos.

Arquivos: `meta/service.py`, `meta/repository.py`, `meta/aggregate.py`, `meta/providers/riot.py`, `test_meta_reference.py` e migration `0008`. Explique processamento em lote, materialização, deduplicação, publicação atômica, limite de consultas versus latência local, e por que a associação entre itens e resultados não prova causalidade. Os resumos não são um classificador oficial de composições nem um benchmark de conselhos do modelo. Veja [aula 19](19-high-elo-reference.md) e [resultados reais](../verification/high-elo-reference.md).

## Relevância e associação correta de evidências — 07/12/2026

Uma revisão de três respostas reais encontrou avisos repetidos, custo desconhecido descrito como amostra insuficiente e estatísticas de uma composição aplicadas a outra só porque ambas tinham Ahri. A resposta passava na validação de referências: a consulta existia, mas a frase não estava comprovada. Isso ilustra a diferença entre validar um contrato e validar significado.

A correção separa orientação de linguagem no prompt `3.6.0` e comparação determinística no backend. A ferramenta cruza até dez núcleos pessoais com chaves exatas de todos os grupos do snapshot; não depende só dos três primeiros retornados. Motivos estruturados distinguem falta de custo, poucos exemplos e escopo incompatível. O teste muda a sinergia mantendo o campeão e impede emprestar as mesmas estatísticas. Outro teste preserva grupos relevantes fora da lista mais frequente.

Explique por que diminuir ressalvas genéricas não autoriza esconder incerteza decisiva, por que elogiar adaptação exige evidência e por que três grupos encontrados não significam três composições fortes. Um teste de contexto inicialmente falhou com instruções longas; encurtá-las preservou o limite existente e as evidências, sem elevar a cota. Testes locais não comprovam melhora de tom do modelo real. Veja a [verificação](../verification/coach-meta-relevance.md).

Em seguida, uma pergunta real de BiS falhou porque o modelo usou `Ahri` em um filtro que exigia `DA_19_Ahri`. O banco tinha três builds elegíveis com 56, 84 e 33 observações. A resolução de entidades agora aceita somente ID exato ou nome formatado único no snapshot autorizado, com motivos próprios para nome desconhecido/ambíguo e registro da resolução. Explique por que validar tipos não garante identificar a entidade e por que um retorno vazio não autoriza concluir “poucos dados”. A regra de vinte observações foi preservada, e a correção foi conferida com os agregados reais por HTTP, sem gastar Gemini.

## Cruzamentos e incerteza sem delegar contas à IA — 07/12/2026

O proprietário autorizou seis melhorias estatísticas. A implementação materializa itens/builds por núcleo, variações com/sem peça, patamares de sinergia, disputa final, distribuição/risco e uma faixa aproximada da colocação média. Usa as mesmas tabelas e preserva as chaves do agrupamento anterior; o algoritmo de materialização ganha uma versão nova. Reprocessar verifica os hashes dos lobbies e publica de forma atômica, sem baixar partidas ou chamar o Gemini.

Um problema concreto aparece ao comparar Leona em um núcleo com 315 tabuleiros: 314 contêm a unidade e só um não a contém. A diferença numérica não sustenta um impacto preciso. O backend mantém contagens e métricas, sinaliza o grupo pequeno e omite esse delta. Outro ponto é distinguir dois tabuleiros no mesmo lobby de duas partidas independentes: a faixa da média usa resíduos agrupados por lobby, exige trinta lobbies e não inventa certeza quando não existe variação observada.

O processamento real de 487 partidas levou 12,679 segundos incluindo leitura/cálculo/publicação; foram preservados todos os registros originais e os 42.624 contadores-base. Explique por que isso é processamento determinístico e materialização, não RAG vetorial; por que um agrupamento por unidade equipada pode escolher um tanque; e por que uma prova de cálculo correto não comprova causalidade ou qualidade das respostas do modelo. Arquivos: `meta/contexts.py`, `statistics.py`, `aggregate.py`, `repository.py`, `service.py` e `test_meta_statistics.py`. Veja a [aula 20](20-contextual-statistics.md).

Na revisão de 08/12, os 362 testes de API passaram, mas uma reprodução dirigida encontrou o caso inverso ainda não coberto: só um tabuleiro com a peça e 79 sem ela, com delta exposto ao usar mínimo um. Também mostrou resolução de nomes diferente entre ferramentas. Esses pontos foram identificados e registrados, não corrigidos durante a análise. Explique por que testes verdes não garantem cobertura das invariantes, por que regras de comparação devem ser simétricas e por que uma organização modular não demonstra capacidade de executar várias instâncias ou coletar uma região inteira. Veja a [revisão crítica](../verification/architecture-review-20261208.md).
