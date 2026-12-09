# 21 — Coleta maior, worker e conferência de fatos

## O objetivo

Antes, aumentar a quantidade de partidas também aumentava os dados que o Python precisava manter na memória. A coleta dependia do processo da API. Agora podemos pedir um trabalho, guardá-lo no banco e deixá-lo para um processo separado executar. O chat continua lendo estatísticas prontas.

Uma chave maior permite mais consultas conforme a autorização da Riot. Ela não acrescenta ao endpoint informações que o jogo não fornece, como a sequência de gastos por rodada. Também não prova que nossa amostra representa todo o servidor.

## Os conceitos no fluxo real

```mermaid
flowchart LR
    A[Pedido explícito na API] --> B[(meta_jobs: fila)]
    B --> C[Worker com posse exclusiva]
    C --> D[(Candidatos e lobbies anonimizados)]
    D --> E[Cálculo em lotes e banco temporário]
    E --> F[(Snapshot em preparação)]
    F --> G[Publicação completa em uma transação]
    G --> H[Consulta de estatísticas pronta]
    H --> I[Gemini interpreta os dados]
    I --> J[Backend confere fatos declarados]
```

**Job** é um pedido persistido, com estado, resultado ou erro. **Worker** é o processo que executa esse pedido. **Checkpoint** registra até onde a coleta chegou. **Lease** impede dois processos do mesmo papel no mesmo banco. **Fence** confere se o processo ainda possui o trabalho e se foi solicitada uma pausa antes de prosseguir. Não são conceitos exclusivos de IA.

O worker não repete automaticamente um trabalho interrompido: ele pausa. As chamadas reservadas continuam consumidas, pois não temos como garantir que uma resposta perdida não chegou a ser processada pela Riot. Retomar é uma decisão explícita.

**Materialização** significa calcular e guardar resultados para consultas posteriores. Não estamos colocando milhares de partidas dentro do prompt nem criando embeddings de cada partida. As contas continuam em Python/SQL; RAG recupera textos explicativos, e o modelo combina os textos e resultados consultados para responder.

## Onde está implementado

| Responsabilidade | Código |
| --- | --- |
| Enfileirar, assumir, pausar e concluir | `apps/api/app/modules/meta/jobs.py` |
| Executar e conferir a posse | `apps/api/app/modules/meta/worker.py`, `scripts/run_meta_worker.py` |
| Buscar fontes em páginas e conferir hashes | `apps/api/app/modules/meta/sources.py` |
| Acumular estatísticas em disco | `apps/api/app/modules/meta/streaming.py` |
| Publicar somente um resultado completo | `apps/api/app/modules/meta/publisher.py` |
| Selecionar, mapear e consultar resultados | `meta/query_builder.py`, `meta/read_models.py`, `meta/queries.py` |
| Coordenar o acesso Riot entre processos | `apps/api/app/modules/players/pacing.py` |
| Conferir os números declarados pelo modelo | `apps/api/app/modules/coach/claims.py` |

Por exemplo, `comparison_status="insufficient_with"` significa que há poucas observações com uma unidade. Mesmo que existam muitas sem ela, não mostramos uma diferença precisa como se ambos os lados tivessem bom suporte. E `min_item_records=3` seleciona três registros; não afirma que todos sejam itens completos ou a melhor combinação possível.

A identidade da referência inclui o conteúdo do catálogo revisado. Se esse catálogo mudar, um reprocessamento explícito pode gerar outra referência. Isso evita tratar um cálculo antigo como atualizado só porque o arquivo de custos mudou.

## O que os testes demonstram

`test_meta_worker.py` cobre fila, posse, retomada, reservas, cancelamento, retenção e coordenação entre conexões. `test_meta_streaming.py` compara a nova fórmula com o calculador anterior em dados controlados, inclusive covariância e unidades ausentes em uma janela. `test_meta_grounding.py` verifica nomes, filtro de itens, snapshot fixo e rejeição de valores, grupos ou janelas trocados. `test_meta_postgres.py` só executa com um banco PostgreSQL de teste configurado.

O teste do worker sobre uma cópia da base real comparou 147.511 grupos/janelas das 487 partidas e preservou os valores anteriores das 21 tabelas. Não precisou de novas consultas externas. Os números e limitações das medições estão no [registro de verificação](../verification/durable-reference-processing.md).

Uma resposta pode copiar corretamente uma taxa e ainda dar um conselho ruim. Por isso temos duas verificações distintas: contratos automáticos dos dados e revisão semântica de respostas reais pela rubrica de relevância, fundamentação, especificidade, utilidade e incerteza. Novos casos de revisão não são resultados de avaliação; precisam ser aplicados a respostas efetivamente geradas.

## Corrigir o número sem pedir que a IA o copie — Coach 3.9.0

Encontramos uma falha real: a consulta retornou estatísticas da Vayne, mas uma declaração da resposta não passou na validação e o usuário ficou sem resposta. O registro antigo não guardou qual campo divergiu, então não afirmamos que foi arredondamento. Era um contrato frágil: a IA precisava copiar tanto o valor quanto identificadores longos exatamente.

Agora a ferramenta fornece uma referência curta ao grupo. A IA pode escrever `média {{m1g1.average_placement}} em {{m1g1.board_count}} observações`. O backend consulta os valores reais e escreve, por exemplo, `média 3,31 em 29 observações`. O texto continua sendo construído pelo modelo; esse preenchimento só controla os números explicitamente referenciados. Os valores exatos e as referências completas são registrados pelo código, não copiados pela IA. Veja `coach/facts.py` e `coach/claims.py`.

Se a interpretação ainda contiver uma referência numérica inválida, `coach/fallback.py` pode apresentar somente os resultados da última consulta válida, avisando que a interpretação não foi confirmada. É um retorno limitado e verificável. Ele descarta o texto rejeitado, não adivinha quais números o modelo queria usar e não chama o Gemini novamente. A execução da geração continua marcada como falha; a resposta entregue registra que veio dos dados verificados. Se a última consulta não tem dados, não recuperamos uma consulta anterior como se atendesse à pergunta atual.

Isso é uma forma de degradação controlada: preservar a parte útil sem mentir sobre o que funcionou. Não prova que qualquer frase da IA ficou correta nem resolve HTTP 503, traduções de itens ou uma escolha ruim de ferramenta. O teste `test_numeric_delivery.py` verifica os dois caminhos, escopo, ausência de texto rejeitado, idempotência e consumo de chamadas. Os [resultados reais](../verification/numeric-answer-delivery.md) incluem uma reprodução local com a consulta salva, sem alterar a conversa nem gastar a API.

## Alternativas, limites e erros comuns

Uma fila SQL atende a um worker local. Redis/Celery, várias réplicas e armazenamento analítico podem fazer sentido quando houver demanda e medições. Colocá-los agora não demonstraria capacidade regional. A API ainda aceita um processo proprietário; não temos coordenação distribuída completa de geração ou autenticação pública.

Erros comuns: aumentar apenas `target_games`; apagar fontes para caber no limite e perder a possibilidade de auditoria; usar só um lado de uma comparação; chamar três registros de itens de BiS completo; atualizar o horário do cálculo e dizer que as partidas são novas; considerar uma resposta com JSON válido como verdade comprovada.

## Experimentos locais

1. Execute `scripts/benchmark_meta.py --games 1000` e depois `--games 10000`, um de cada vez. Compare tempo, memória e quantidade de grupos. São dados fictícios e isolados; não consomem chaves.
2. Em uma base de teste, solicite uma coleta e desligue o worker. Observe a pausa e a preservação das reservas; retome explicitamente.
3. Troque o valor de uma declaração numérica em um teste. Veja a rejeição mesmo quando o ID da evidência existe.
4. Compare duas perguntas: “qual é a mais popular?” e “qual tem melhor colocação?”. A escolha da métrica faz parte da qualidade da resposta, não da validade do JSON.

## Para a entrevista

- Por que o worker não começa uma coleta sozinho quando reinicia?
- Como as fontes de uma referência permanecem recalculáveis?
- Por que usamos publicação em preparação em vez de escrever diretamente no resultado visível?
- O que muda entre validade do schema, conferência factual e qualidade semântica?
- Por que 10.000 partidas fictícias com poucos grupos não demonstram capacidade para todas as partidas do servidor?
- Que métricas e testes você exigiria antes de adicionar vários workers ou trocar SQLite por PostgreSQL em produção?
