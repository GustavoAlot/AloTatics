# 17 — Analisar exatamente as partidas pedidas

## Definição e objetivo

Uma resposta pode citar dados reais e ainda responder à pergunta errada. “Últimas cinco partidas” define um recorte; o histórico inteiro da conversa é outro. Grounding confirma a relação com evidências. Cobertura confirma quais partidas foram analisadas. Nenhum dos dois, sozinho, prova qualidade da interpretação.

O objetivo desta mudança é selecionar o recorte no backend, calcular suas estatísticas e exigir uma observação por partida. O modelo recebe dados para interpretar, sem escolher outro jogador, set, patch ou fila.

## Fluxo implementado

```text
pergunta explícita → pedido de N partidas → recorte temporário autorizado
       → uma leitura e um dashboard → get_recent_matches(count)
       → métricas Python + quadros finais limitados
       → resumo + observações por índice → validação de cobertura → banco e chat
```

`coach/window.py::requested_window` reconhece formas simples como “últimas 5 partidas”, “cinco últimas partidas” e “5 partidas mais recentes”. O limite por pergunta é dez. Não é um classificador universal: negações, ambiguidades e expressões não previstas exigem cuidado. A pergunta é dado não confiável; sua contagem nunca concede acesso a outro perfil ou filtro.

`coach/service.py::snapshot` recebe um limite interno opcional e usa uma única leitura. Todas as ferramentas daquele turno veem o recorte reduzido. `initial_context` informa o limite correto e omite respostas antigas nessa revisão explícita. A conversa salva continua com o limite original; a pergunta seguinte pode voltar a usá-lo. O manifesto privado registra as janelas de snapshots realmente selecionadas.

`analytics/recent.py::recent_matches` calcula a média e as taxas pela função existente `calculate_metrics`. As observações contêm colocação, nível final, versão conhecida, estrelas, itens e traits ativas, nunca ouro/rerolls por rodada ou custo inferido de `rarity`. Rótulos formatados não mudam os identificadores gravados. Há contadores de unidades, itens e traits omitidos.

O pacote preserva todas as partidas e seus denominadores. Quando fica grande, remove observações inteiras até caber no limite de caracteres, sem aumentar os limites do Coach. “Cinco partidas completas no recorte” não significa que todas as unidades de cada quadro foram enviadas.

## Contrato nativo e validação

O SDK continua recebendo as declarações das funções. `allowed_function_names` restringe a escolha elegível sem remover da conversa uma declaração já usada. A primeira chamada de um pedido reconhecido deve ser `get_recent_matches` com a contagem autorizada. Depois, consultas de detalhes ou conhecimento continuam possíveis dentro dos limites existentes; um segundo lote é recusado.

`CoachAnswerDraft.match_observations` contém índices e frases curtas. O servidor exige exatamente os índices retornados, sem repetição. A resposta também precisa citar a ferramenta do lote. O resumo `match_window` é montado pelo backend: quantidade solicitada/analisada, métricas, colocações e níveis. Não é uma cópia de números escritos livremente pelo modelo. No chat, o resumo calculado e as notas ficam visíveis ao jogador, sem IDs de execução.

Se houver apenas três das cinco partidas pedidas, o resultado tem três observações, informa a falta das outras duas e exige evidência insuficiente para o pedido completo. As tentativas inválidas não publicam resposta final nem devolvem chamadas já consumidas. Os novos campos são opcionais nos leitores históricos; não houve migração.

## Testes e avaliação real

`test_recent_coach.py` usa fixtures autorais para verificar o recorte, as estatísticas, as omissões, dados insuficientes, limite dez, contagem por extenso e rejeição de substituição pelo resumo global. Também verifica que a conversa não foi alterada e que a próxima pergunta recupera o recorte original. O teste de transporte do SDK verifica nomes elegíveis sem perder IDs e assinaturas nativas. O frontend testa o resumo e o estado parcial.

Oito casos de replay em `coach-window-v1.json` se somam aos dez anteriores. Verificam contratos e orquestração, não compreensão real do Gemini. Os totais atuais são 253 testes de backend, 47 de frontend e 55 casos offline; dois testes PostgreSQL permanecem opcionais e não executados.

Um teste real apenas na demo fictícia consultou cinco partidas em uma ferramenta e concluiu em duas chamadas de modelo. Retornou cinco notas, média 3,2, Top 4 de 80% e uma vitória: números da fixture, não do jogador real. A revisão explícita do agente conferiu esses dados e a comparação, mas apontou repetição e ausência de uma ressalva sobre unidades omitidas. É uma observação de qualidade desse exemplo, não benchmark nem revisão humana. Veja [a verificação](../verification/recent-match-window.md).

## Alternativas, limitações e erros comuns

- Só reforçar o prompt não impede trocar cinco partidas por toda a conversa. O recorte precisa existir nos dados oferecidos.
- Substituir permanentemente os filtros da conversa corrigiria um turno e alteraria os seguintes. O limite aqui é temporário e auditável.
- Somar cinco chamadas de snapshot gastaria o orçamento sem fornecer estatísticas do lote. Uma consulta em lote resolve esse uso implementado.
- Uma nota por índice pode continuar superficial ou conter interpretação incorreta. Cobertura, referências e compreensão são verificações diferentes.
- Uma seleção de resultados pessoais não prova força global de uma composição nem causalidade entre nível e colocação.
- Pedidos com várias janelas diferentes ou frases fora da gramática não têm garantia de interpretação automática.

## Experimentos e entrevista

1. Peça cinco partidas e depois pergunte pelo histórico inteiro. Confira que a conversa original não mudou.
2. Use um recorte com menos partidas disponíveis e observe o denominador real e o aviso parcial.
3. No provedor controlado, substitua o lote por um resumo global ou omita um índice: a resposta precisa ser rejeitada.
4. Por que manter métricas no backend e prosa no modelo? Por que cobertura não prova grounding semântico?
5. Como manter o histórico nativo de ferramentas e restringir a próxima escolha sem executar funções arbitrárias?

Veja [ADR 0012](../decisions/0012-scoped-recent-match-coaching.md).

## Contexto não é cota de respostas — 07/12/2026

Uma falha real ocorreu depois de consultar cinco partidas e três textos: havia espaço na cota de chamadas, mas o próximo pedido ultrapassaria os 24 mil caracteres permitidos pelo aplicativo. Cada consulta repetia os mesmos avisos que já estavam no contexto inicial. Esse limite é de tamanho da requisição; ele não mede tokens nem quantidade de respostas diárias. Uma pergunta também pode usar mais de uma chamada ao modelo.

`CoachService.fit_context`, em `coach/service.py`, remove primeiro somente cópias exatas desses avisos no JSON enviado, apontando para os avisos originais. Os resultados completos continuam salvos. Se ainda faltar espaço, remove pares inteiros da memória antiga e informa quantos omitiu; mantém a pergunta atual, todos os quadros, todos os trechos e as assinaturas nativas em memória. O manifesto de cada etapa registra os contadores e o hash do conteúdo realmente enviado. Dados atuais que não couberem continuam causando uma falha antes de reservar outra chamada.

`test_coach_context.py` reproduz a mesma sequência controlada com e sem a correção: sem compactação, falha após duas chamadas; com ela, conclui em três mantendo as cinco observações e as três fontes. Há testes adicionais para memória opcional, resultados completos e IDs/assinaturas preservados. Não foi necessário reenviar a conversa pessoal ao Google. Perguntas de entrevista: por que retirar avisos repetidos antes de memória? Como guardar o resultado completo e auditar um contexto mais compacto? Por que aumentar a cota diária não corrigiria esse erro? Veja [verificação](../verification/coach-context-budget.md).
