# 18 — Dados observados, amostragem e análise sem inventar o meta

## Objetivo e conceitos

Transformar os quadros finais que a Riot realmente fornece em evidências úteis para o Coach. Agregação determinística combina observações segundo uma regra explícita; amostra é o conjunto que realmente foi coletado; associação descreve resultados conjuntos, sem provar causa. O LLM interpreta os valores calculados em Python. Os textos do RAG continuam fornecendo conceitos e orientações; eles não calculam a taxa de vitória dos jogadores.

Um campeão com dois itens iguais precisa preservar as duas cópias. Duas cópias idênticas desse campeão no mesmo quadro não podem transformar uma vitória em duas partidas vencidas. O conjunto com oito quadros de um lobby representa uma partida e oito resultados relacionados, não oito experimentos independentes. Dez lobbies locais não equivalem ao meta global.

## Fluxo implementado

1. A atualização de um perfil busca uma lista limitada de partidas desse jogador. A mesma resposta de detalhe contém o lobby; nenhuma busca pelo histórico dos adversários é feita.
2. `players/providers/normalize.py` valida os dados e constrói `MatchAcquisition`. O DTO do lobby guarda apenas metadados do jogo e oito quadros finais, sem nomes, Riot IDs ou PUUIDs. Campos inesperados ficam fora do DTO persistido.
3. `players/repository.py` grava o histórico pessoal, o lobby e o ranking observado em uma transação. Falha no lote ou na gravação preserva o estado anterior. A migração `0007` adiciona duas tabelas sem alterar os snapshots antigos.
4. `players/observations.py` deduplica pela partida/origem e limita retenção e quantidade. `analytics/patterns.py` calcula grupos, médias, Top 4 e vitórias, separando set, versão e fila.
5. A visão geral mostra a amostra pessoal ou os lobbies. O Coach pode consultar `get_observed_patterns`; os Insights recebem um recorte pequeno dos padrões pessoais. O modelo não escolhe outro jogador ou outro set.

Arquivos reais: [normalização](../../apps/api/app/modules/players/providers/normalize.py), [persistência](../../apps/api/app/modules/players/observations.py), [cálculos](../../apps/api/app/modules/analytics/patterns.py), [ferramentas](../../apps/api/app/modules/coach/tools.py), [interface](../../apps/web/src/features/analytics/patterns-view.tsx).

## Exemplo verificável

No teste independente, uma build aparece em dois quadros: colocações 1 e 8. O primeiro quadro contém duas cópias idênticas da unidade. O resultado correto é duas observações de partida, três unidades, média 4,5, Top 4 de 50% e vitória de 50%. Outro teste usa um lobby completo: uma partida, oito quadros, média 4,5, Top 4 de 50% e vitória de 12,5%. Esses números são dos testes, não resultados do jogador real.

`test_observed_patterns.py` também verifica deduplicação entre perfis, exclusão de identidades, rollback, preservação do hash antigo, campos ausentes versus zero, retenção, isolamento de origem/set/patch/fila, argumentos proibidos, corpus vazio e execução com um único dashboard. Os testes da interface verificam denominadores, troca da amostra, ausência de oponentes fictícios e bloqueio de consultas privadas na demo pública.

## Catálogo e limites

`players/catalog.py` lê um catálogo oficial versionado separado dos dados do jogador. Custo só vem de `cost` explícito e patch compatível. `rarity` e o antigo `tier` não são usados para isso. Versão desconhecida continua desconhecida. Desbloqueios do Set 19 vêm do export oficial revisado, com HTML removido para exibição como texto.

Ouro restante não explica quanto foi gasto. Nível final não mostra quando o jogador subiu de nível. Dano a jogadores não mede DPS de um campeão. Dados de augments escolhidos, posicionamento e rerolls não foram inventados. Formação agrupada significa multiconjunto de unidades e faixas de traits ativas, sem pretender identificar todos os arquétipos.

Remover identificadores não torna impossível reencontrar um jogo público por horário e quadro. A associação com a partida permanece privada para deduplicar. Guardar apenas quadros por até 30 dias reduz exposição; não substitui políticas e autorização para um produto público. Resultados agregados usados em respostas continuam no histórico privado mesmo após expirar o lobby bruto.

## Alternativas, erros e experimentos

Poderíamos guardar todas as respostas brutas, mas isso coletaria identidades desnecessárias. Poderíamos agrupar apenas por trait dominante; essa visão antiga continua disponível, porém não distingue formações com unidades diferentes. Tabelas agregadas materializadas e classificadores mais sofisticados só fazem sentido quando uma necessidade medida justificar sua manutenção.

Erros comuns: chamar Top 4 de vitória; somar duas cópias como duas partidas; comparar filas diferentes; tratar amostra local como representativa; misturar patches desconhecidos com o patch atual; preencher ausente com zero; comparar LP através de mudanças de elo como uma escala linear; dizer que uma build causou vitória.

Experimentos sem chave: rode `.venv/Scripts/python.exe -m pytest apps/api/tests/test_observed_patterns.py -q`; altere os fixtures para três estrelas ou dois itens iguais e observe os grupos; compare a amostra pessoal com o corpus vazio da demo. No ambiente privado, atualizar um perfil real importa seus lobbies com uma chave Riot válida. Nenhuma chamada de IA é necessária para consultar as estatísticas.

## Entrevista

- Como uma chave de partida evita duplicar lobbies encontrados por dois perfis?
- Qual a diferença entre oito resultados correlacionados e oito partidas independentes?
- Por que preservar um snapshot antigo mesmo depois de aprender a capturar um campo novo?
- Como demonstrar que rollback inclui o jogador, o lobby e o ranking?
- O que o hash permite conferir e o que deixa de ser reproduzível após expirar a fonte?
- Por que estatísticas estruturadas e conhecimento de RAG têm responsabilidades diferentes?
- Por que um teste do loop nativo não prova que a próxima resposta real será estrategicamente boa?
