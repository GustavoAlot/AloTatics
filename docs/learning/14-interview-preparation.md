# Preparação para entrevistas — AloTactics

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

## Perguntas para fases futuras

Ainda sem respostas atribuídas ao código atual: como calibrar chunks/top-k/limiar em um corpus grande; como validar pgvector num servidor real e sob carga; quando LangGraph ou MCP se justificam; como avaliar fundamentação e prompt injection de forma ampla/calibrada.

Ao implementar, registre o arquivo e o teste que sustentam cada resposta. Não apresente o posicionamento profissional completo de “plataforma com agentes e RAG” como entregue antes disso.
