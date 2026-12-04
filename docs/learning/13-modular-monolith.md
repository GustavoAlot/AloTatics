# 13 — Monólito modular e organização por funcionalidade

## Definição e propósito

Monorepo é manter projetos relacionados no mesmo repositório. Monólito modular é executar uma aplicação cujas responsabilidades estão divididas em módulos internos. São decisões diferentes: o AloTactics tem web e API no mesmo monorepo; a API é um monólito modular com um banco compartilhado.

O objetivo desta refatoração é localizar uma funcionalidade sem atravessar várias pastas globais. Antes, alterar Coach envolvia `api`, `services`, `repositories`, `schemas` e `ai`. Agora o fluxo está em `apps/api/app/modules/coach`, com camadas internas. No frontend, componentes, contratos, estilos e chamadas ficam em `src/features/coach`.

## Exemplo real e fluxo

Uma pergunta entra em `modules/coach/router.py`, que aplica a política compartilhada de `api/access.py`. `service.py` coordena a conversa, usa o contrato de geração e executa somente as ferramentas de `tools.py`. `repository.py` persiste conversas/turnos; `models.py` declara suas tabelas. `schemas.py` valida mensagens e respostas; `prompt.py` guarda a instrução versionada.

O service recebe implementações na composição de `main.py`. Ele conhece os contratos existentes de geração, sem precisar construir o adapter Gemini. O frontend segue `app/.../page.tsx` → `features/coach/coach-view.tsx` → `features/coach/api.ts` → `shared/http.ts`. Os contratos Zod continuam validando a resposta HTTP.

## A mudança não foi só de pasta

`ExecutionRepository`, em `modules/generation`, passou a cuidar de reservas, cotas, cooldowns e recuperação usados por diagnóstico e Coach. `AnalysisRepository`, em `modules/diagnostics`, cuida dos relatórios. Antes, o Coach dependia do repositório de análises para contar chamadas.

As tabelas foram movidas para seus módulos, mantendo nomes, campos, chaves e o mesmo banco. `model_registry.py` reúne o metadata antes das migrações. O diagnóstico ainda grava relatório e sucesso da execução na mesma transação: modularidade não pode quebrar a atomicidade corrigida na etapa anterior.

Regras de acesso saíram das rotas específicas e foram para a política HTTP compartilhada. `StrictModel`, parsing de Retry-After e tipos comuns de execução deixaram de depender de uma funcionalidade específica. Formatação e filtros saíram do componente completo de dashboard para arquivos reutilizáveis.

## Testes e evidência

`apps/api/tests/test_architecture.py` verifica direção das dependências, ausência de ciclos entre funcionalidades, separação de providers, independência das rotas e registro de todas as tabelas. ESLint protege `shared` e impede funcionalidades de importar a composição de rotas. `apps/web/tests/architecture.test.ts` detecta ciclos de imports em runtime.

Esses testes complementam os testes de comportamento. Na refatoração, o OpenAPI antes/depois ficou idêntico, com 16 caminhos e 49 schemas; a comparação ORM não encontrou divergência e todos os registros do banco foram preservados. Resultados finais e limites estão na [verificação](../verification/feature-modules.md).

## Alternativas e limites

Organizar só por camadas é uma alternativa simples. Conforme crescem os assuntos, pastas globais de services e repositories podem dificultar encontrar tudo de uma funcionalidade. Agrupar por funcionalidade mantém essas camadas próximas. Microsserviços introduziriam implantação, rede e transações distribuídas que este projeto ainda não precisa.

Não aplicamos todas as abstrações de Clean Architecture ou DDD. O SDK nativo continua visível no contrato do Coach, e o mesmo banco permite transações entre relatório e execução. O Coach reutiliza o schema de filtros já persistido para preservar compatibilidade; isso não lhe dá dependência do service de diagnóstico. As escolhas são explícitas e testáveis.

Erros comuns: mover arquivos mantendo dependências circulares; transformar `shared` numa pasta de qualquer coisa; criar ports/repositories vazios; dividir bancos e perder atomicidade; atualizar produção ou gerar outra resposta de IA só para testar reorganização. Nenhuma mudança de pasta comprova escalabilidade distribuída.

## Experimentos e entrevista

Em uma alteração temporária, faça um service importar uma rota e execute o teste de arquitetura; ele deve falhar. Experimente importar uma funcionalidade de um arquivo `shared` do frontend: o lint deve impedir. Desfaça essas mudanças depois do experimento. Para adicionar uma ferramenta do Coach, comece no módulo correspondente e preserve os testes de limites/escopo.

Perguntas úteis: qual a diferença entre monorepo e monólito modular? Por que manter camadas dentro da funcionalidade? Quem é dono da cota compartilhada? Como preservar uma transação entre dois módulos? Que evidência mostra que a refatoração não mudou o contrato HTTP? Quando uma colaboração entre módulos passa a indicar uma fronteira ruim?
