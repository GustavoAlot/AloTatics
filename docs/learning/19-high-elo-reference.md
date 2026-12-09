# Da partida ao resumo que o Coach consulta

## Objetivo

Responder perguntas sobre composições, unidades e itens usando uma amostra observada do alto elo. O Gemini interpreta os resultados; nosso código coleta, calcula e guarda os números. A coleta funciona mesmo quando o Gemini está indisponível.

## Dois trabalhos diferentes

Uma **tarefa de preparação** busca partidas, valida a resposta, remove identificadores e salva quadros finais. Depois calcula e publica resumos. Esse trabalho pode demorar por causa do ritmo permitido pela Riot.

A **consulta do chat** lê o resumo já publicado. Ela não baixa mil partidas e não envia todos os tabuleiros ao modelo. Só os grupos relevantes e seus limites entram no contexto. Essa separação é uma aplicação simples de processamento em lote e materialização de resultados.

```mermaid
flowchart TD
    A[Ranking BR por PDL] --> B[Históricos dos jogadores selecionados]
    B --> C[IDs únicos e janela limitada]
    C --> D[Quadros finais sem identidades]
    D --> E[Banco: meta_lobbies]
    E --> F[Cálculo em Python]
    F --> G[Publicação atômica de resumos]
    G --> H[Consulta SQL pelo Coach]
    H --> I[Gemini explica a amostra]
```

## Como isso aparece no código

| Arquivo | Responsabilidade |
| --- | --- |
| `meta/providers/riot.py` | Consultar os três rankings altos, ordenar por PDL e buscar históricos/detalhes. Usa o mesmo cliente Riot da aplicação. |
| `meta/service.py` | Controlar execução, pausa/retomada, escopo, progresso e publicação. |
| `meta/repository.py` | Reservar consultas, salvar aquisição/cursor juntos e ler resumos prontos. |
| `meta/aggregate.py` | Calcular grupos e contadores, sem LLM nem rede. |
| `meta/models.py` | Definir as quatro tabelas exercitadas pelo fluxo. |
| `coach/tools.py` | Expor `get_meta_reference`, com argumentos limitados e escopo do servidor. |
| `diagnostics/context.py` | Incluir a referência compatível no catálogo de evidências dos Insights. |
| `scripts/collect_meta.py` | Iniciar, consultar, pausar e retomar pela API local. |

Os caminhos relativos acima começam em `apps/api/app/modules/`, exceto o script.

## O que significa materializar

Para um grupo, guardamos quantidade de quadros, soma das colocações, primeiros lugares e Top 4. Ao consultar, calculamos a média e os percentuais a partir desses contadores. Não precisamos percorrer os tabuleiros novamente para responder à mesma pergunta.

Uma nova atualização pode reutilizar partidas salvas sem baixá-las novamente. Nesta versão, a **preparação refaz os agregados da amostra selecionada e limitada**, enquanto a aquisição é incremental. Não é atualização matemática incremental de cada contador, nem recálculo de toda a história do aplicativo. Essa escolha mantém exclusão de duplicatas, janelas, limites e mudanças de amostra mais simples de verificar.

Os resumos ficam em `meta_snapshots` e `meta_stat_groups`. Uma transação publica o conjunto completo daquele set/patch. Se a gravação falhar, o snapshot anterior continua disponível. Isso evita o chat ler metade da atualização.

Quando a resposta usa essa referência, Coach e Insights mostram uma nota pequena com quantidade de partidas, set, disponibilidade do patch e data. Essa informação vem do backend, não de um texto que o modelo pode inventar. Detalhes de execução e identificadores permanecem fora da tela do jogador.

## Amostra e significado dos números

Mil lobbies completos contêm oito mil resultados finais, mas continuam sendo mil partidas. Os resultados dentro de um lobby são relacionados: só existe um primeiro colocado. Uma unidade repetida com a mesma build no mesmo quadro não vira duas vitórias.

Um grupo frequente com boa colocação é uma associação observada. Não prova que seu item causou a vitória. Estrelas, composição, habilidade, disponibilidade de recursos e momento do jogo também influenciam. A API não fornece o histórico necessário para reconstruir essas decisões.

Uma composição nesta implementação é um **núcleo aproximado**: a unidade priorizada por itens/estrelas junto da trait ativa dominante. Ela não identifica necessariamente o carry e não substitui um classificador revisado de arquétipos. A lista de unidades anexada é um exemplo final real do grupo, não uma receita ideal.

Só usamos custo explícito de catálogo compatível com set/patch. Se a Riot retornar versão desconhecida, os resultados permanecem disponíveis com essa ressalva, mas não inventamos que a versão é a atual ou que determinada unidade tem um custo conhecido naquele jogo.

## Pausa, orçamento e retomada

Cada tentativa HTTP reserva uma consulta antes do envio, inclusive retries reais. O orçamento da coleta é independente do orçamento do Gemini. Se a Riot limitar ou o processo for interrompido, o trabalho fica pausado. A retomada começa pelo cursor salvo; inicializar a aplicação não dispara novas chamadas.

Uma falha ao salvar uma aquisição não avança o cursor. Isso exige restaurar também o estado em memória antes de salvar a falha. Apenas envolver o INSERT em uma transação não basta se um `finally` gravar depois o cursor incorreto. `test_failed_acquisition_commit_does_not_advance_checkpoint` reproduz esse problema.

O ranking vazio pode omitir `queue`. Uma lista vazia é tratada como vazia; uma lista populada deve ser da fila correta. A seleção considera Mestre, Grão-Mestre e Desafiante, por PDL, sem transformar adversários em novos alvos de coleta.

## Testes e experimentos

`test_meta_reference.py` usa dados próprios e um provedor simulado para verificar deduplicação, privacidade, reservas, pausa/retomada, rollback, denominadores, tendências, filtros, custos desconhecidos e integração com Coach/Insights. O teste do adaptador usa transporte HTTP simulado e confere hosts/rotas e chave somente no cabeçalho.

Esses testes não provam que uma recomendação estratégica do modelo é boa. A coleta real, tempo de cálculo/consulta e preservação do banco são registrados separadamente na [verificação](../verification/high-elo-reference.md). PostgreSQL e qualidade semântica real continuam sendo avaliações distintas.

Experimentos úteis: consultar a mesma referência duas vezes e verificar ausência de novas chamadas Riot; repetir uma coleta e observar reutilização; pausar e retomar; comparar mínimo de vinte e cinquenta observações; consultar custo em versão desconhecida; comparar as duas janelas sem confundir popularidade com força.

## Alternativas e perguntas de entrevista

Recalcular tudo no chat aumenta custo e latência. Manter contadores incrementalmente a cada partida evita parte do cálculo, mas complica remoções, janelas e mudanças do agrupamento. Para esta amostra limitada, recalcular no trabalho separado e ler resultados materializados é uma escolha simples de testar. Um broker distribuído só seria justificado por uma necessidade medida.

Explique: como evitar contar o mesmo lobby duas vezes? Por que a quantidade de jogadores selecionados não prova o elo histórico de todos os participantes? Como publicar sem expor dados parciais? Por que um snapshot com hash não é prova da qualidade do conselho? Qual é a diferença entre baixar dados, calcular estatísticas e chamar o Gemini?

## Melhorar a conversa também exige melhorar a consulta

Ao revisar respostas reais, apareceu um erro que não se resolve só pedindo ao modelo para ser mais simpático: ele pegou os números de um grupo com Ahri e os aplicou a outro grupo com Ahri. A ferramenta tinha retornado apenas os primeiros grupos por frequência. Ter o mesmo campeão não torna dois núcleos iguais.

Agora `get_meta_reference(compare_recent_count=5)` passa as cinco partidas do dashboard autorizado para `meta/repository.py`. `composition_definition` em `meta/aggregate.py` aplica a mesma regra já usada nos lobbies: unidade priorizada por itens/estrelas e sinergia ativa dominante. O banco procura a chave exata no snapshot publicado, mesmo se o grupo não apareceu entre os mais frequentes. Isso não é busca por embeddings: é uma consulta estruturada e determinística.

O retorno diferencia grupo encontrado com amostra mínima, poucos exemplos, grupo não observado e versão/fila/set incompatível. Encontrar três núcleos não significa que três composições sejam boas: ainda é necessário olhar os resultados de cada grupo. Ausência na amostra também não prova que uma composição seja ruim. O algoritmo continua aproximado e pode priorizar um tanque equipado; não descobriu automaticamente o carry ou o arquétipo oficial.

Outro erro foi dizer “faltam partidas” quando faltava identificar o custo. `MetaReport.reason` torna esses motivos explícitos. O prompt `3.6.0` pede respostas diretas e mantém limitações para auditoria sem obrigar a repetir um aviso em cada mensagem. Não se deve afirmar que o jogador adaptou bem os itens só porque terminou em segundo.

`test_meta_reference.py` testa um grupo fora do top retornado e o mesmo campeão com outra sinergia. `test_coach_context.py` garante que os novos comandos não prejudiquem a leitura das evidências no orçamento existente. Esses testes comprovam o mecanismo; uma nova resposta real ainda precisa ser avaliada quanto ao tom e à qualidade do conselho. Veja a [revisão registrada](../verification/coach-meta-relevance.md).

Experimento: mantenha campeão e itens, altere apenas a sinergia dominante no dado de teste e observe a mudança do grupo. Em entrevista, explique por que consultar a chave correta resolve um erro factual que uma simples instrução de “seja mais preciso” não garante resolver.

Outro caso real apareceu na pergunta sobre a build da Ahri: o Gemini mandou `character_id="Ahri"`, mas o banco usa `DA_19_Ahri`. A busca exata voltou vazia e o modelo disse que faltavam vinte observações. Havia builds com 56, 84 e 33 exemplos. O problema era identificar a unidade, não falta de dados ou uma proibição de falar sobre itens.

`meta/repository.py` agora resolve nome formatado único para o ID presente no snapshot selecionado, sem adivinhar prefixos nem buscar em outro set/patch. Nomes desconhecidos e ambíguos têm motivos diferentes; IDs e nomes repetidos não levam à escolha arbitrária de um campeão. A consulta original e a resolução ficam na execução salva. O mínimo de vinte continua igual. O prompt `3.6.1` pede uma build observada com suas métricas, não uma certeza absoluta sobre itens obrigatórios.

Esse é um exemplo de **resolução de entidades**: ligar o nome utilizado na pergunta ao registro correto. Pydantic verificar que o argumento é uma string não garante que ele identifica uma entidade existente. Um resultado vazio, sozinho, também não explica se faltou amostra, houve erro de nome ou o filtro estava incompatível. Os testes usam o mesmo nome em IDs distintos para verificar ambiguidade e impedem que uma unidade de outro set/patch seja usada para responder.
