# 20 — Cruzamentos estatísticos, consistência e incerteza

## Objetivo

Transformar “este item aparece em tabuleiros que foram bem” em uma consulta mais específica: **qual campeão, com quantas estrelas, em qual núcleo de composição e com quantos exemplos?** Isso melhora a informação que chega ao Coach. O Python calcula; o Gemini explica os resultados da consulta.

Não usamos embeddings para fazer essas contas. Embeddings ajudam a recuperar textos dos guias; as partidas já têm campos estruturados para agrupar e contar.

## Fluxo implementado

```mermaid
flowchart LR
    A[Lobbies finais já salvos] --> B[Verificar escopo e hashes]
    B --> C[Agrupar por contexto e por lobby]
    C --> D[Contagens, distribuição e intervalo aproximado]
    D --> E[Publicação atômica de um snapshot]
    E --> F[Consulta SQL limitada]
    F --> G[Coach interpreta a evidência]
```

O processamento acontece em uma coleta explícita ou no reprocessamento local, não a cada pergunta. O banco continua usando `meta_lobbies`, `meta_snapshots` e `meta_stat_groups`. Os novos dados cabem nos detalhes versionados dos grupos; não foi preciso criar outra tabela ou serviço.

## Seis melhorias e o que significam

1. **Itens e builds dentro de uma composição.** A unidade, suas estrelas e seus itens ficam ligados à chave do núcleo observado. Consultar Ahri dentro de um núcleo de Ahri não mistura automaticamente todos os outros tabuleiros que também têm Ahri.
2. **Variação com e sem uma peça.** Para cada núcleo, identificamos as unidades observadas e separamos os tabuleiros que contêm ou não cada unidade. As amostras são distintas e somam a base do núcleo. Cópias duplicadas da mesma unidade não duplicam a colocação. Se falta apoio no grupo sem a peça, o sistema mostra a contagem e omite o delta de impacto.
3. **Sinergia por patamar.** Agrupamos nome, patamar ativo e quantidade observada de unidades. Um patamar maior pode estar associado a chegar mais longe, ter emblemas ou outros recursos. A diferença de resultado não demonstra sozinha o efeito da sinergia.
4. **Disputa no lobby final.** Contamos quantos jogadores terminaram no mesmo núcleo aproximado, dentro de cada partida. Isso não revela quem tentou a composição e desistiu, nem toda disputa por unidades compartilhadas entre núcleos diferentes.
5. **Consistência.** Além da média, mostramos mediana, distribuição dos oito lugares, desvio padrão e taxa de 7º/8º. Uma comp sempre em sétimo é consistente, mas ruim: desvio baixo não é sinônimo de recomendação.
6. **Incerteza.** Calculamos uma faixa aproximada para a colocação média, respeitando o agrupamento por lobby. Ela não é a chance de uma composição ser a melhor e não transforma uma amostra selecionada em meta global.

O classificador do núcleo continua igual: prioriza unidade por itens/estrelas e a sinergia ativa dominante. Pode escolher um tanque equipado. Ele não descobriu automaticamente o carry ou os arquétipos oficiais.

## Denominadores: o detalhe que muda a conclusão

Suponha que dois jogadores terminaram no mesmo núcleo em um lobby. Temos **dois resultados de tabuleiro**, mas **uma partida contribuinte**.

- `presence_rate`: percentual de tabuleiros de toda a amostra que contêm o grupo.
- `context_presence_rate`: percentual dos tabuleiros daquele núcleo que contêm a variante/item/unidade.
- `context_game_rate`: percentual das partidas que contêm o núcleo e terminaram com aquela quantidade de cópias.
- `contributing_games`: quantidade de lobbies distintos que contribuíram para aquele grupo.

No caso real Ahri · KDA, houve 315 tabuleiros em 256 lobbies. Desses lobbies, 199 tiveram um núcleo, 55 tiveram dois e dois tiveram três. Somar tabuleiros e somar partidas responde perguntas diferentes.

## Como a faixa de incerteza é calculada

Uma partida sempre distribui seus lugares entre os jogadores. Portanto, tratar seus oito resultados como oito partidas independentes pode distorcer a precisão.

Em `meta/statistics.py`, acumulamos para cada lobby quantos tabuleiros pertencem ao grupo e a soma de suas colocações. Para média `m`, total de tabuleiros `N` e `G` lobbies contribuintes:

```text
resíduo do lobby = soma das colocações do grupo no lobby - m × quantidade no lobby
variância estimada da média = G/(G-1) × soma(resíduo do lobby²) / N²
faixa aproximada de 95% = m ± 1,95996398454 × raiz(variância)
```

É a especialização de uma estimativa robusta por grupos, CR1, para uma média. O código usa momentos acumulados e a biblioteca padrão, sem instalar um pacote de regressão. Conferimos a fórmula com a [implementação oficial do statsmodels](https://www.statsmodels.org/dev/_modules/statsmodels/stats/sandwich_covariance.html).

Exigimos trinta lobbies contribuintes e variação observada. Trinta é uma regra operacional, não uma prova de precisão. Se todos os resíduos de lobby forem iguais a zero, a ausência de variação não vira uma faixa de largura zero apresentada como certeza. Com poucos lobbies, o intervalo fica indisponível e as estatísticas descritivas continuam úteis.

Ainda assumimos que diferentes lobbies oferecem informação suficientemente independente. Repetição de jogadores, seleção de sementes de alto elo e vários rankings comparados geram limitações que essa conta não elimina. A faixa não corrige viés, não prova causalidade e não deve ser usada para afirmar automaticamente que um grupo venceu outro estatisticamente.

## Arquivos e limites reais

- `meta/contexts.py`: define os cruzamentos e as partições com/sem unidade.
- `meta/aggregate.py`: aplica a regra de núcleo existente, calcula as janelas e acumula por lobby.
- `meta/statistics.py`: distribuição, mediana, desvio, risco e intervalo.
- `meta/repository.py`: consulta os grupos salvos, resolve nomes, calcula os denominadores e lê a linhagem de origem.
- `meta/service.py`: reprocessamento explícito, exclusão entre operações, publicação e resumo limitado para a IA.
- `coach/prompt.py` e `diagnostics/prompt.py`: ensinam a interpretar as novas informações sem fazer contas ou prometer causalidade.

Há limites de mil lobbies, quinhentas mil linhas de grupo/janela e sessenta segundos para o cálculo, além de limites nos tamanhos dos quadros e universos de unidades. Falhas preservam a referência anterior. Repetir a versão já publicada não atualiza artificialmente a data das partidas. A consulta do Coach não inicia coleta, reprocessamento ou cobrança.

Os resumos enviados ao modelo retiram campos nulos e avisos repetitivos. Quando necessário, exemplos opcionais de tabuleiro são omitidos explicitamente antes de reduzir a lista. As métricas devolvidas permanecem completas e o fluxo de duas consultas cabe no orçamento existente de contexto. Não aumentamos a cota para acomodar instruções maiores.

## Testes e experimentos

`test_meta_statistics.py` usa dados próprios: itens A/B em grupos com resultados conhecidos, a mesma unidade em núcleos diferentes, uma peça duplicada, um grupo com apenas um exemplo sem a unidade, patamares de sinergia, quantidades de cópias finais e uma faixa calculada manualmente. Também verifica rollback, fonte alterada/ausente, cancelamento, limites e um fluxo nativo de consultas no orçamento de três chamadas.

Nos dados reais já salvos, o reprocessamento de 487 partidas levou aproximadamente treze segundos e as leituras adicionais medidas levaram de nove a 47 milissegundos. São medições locais desse caso, não garantias para todo computador. Os registros originais foram preservados; veja a [verificação](../verification/contextual-reference-statistics.md).

Experimentos: comparar um campeão geral com o mesmo campeão dentro de um núcleo; aumentar o mínimo de observações; comparar a frequência por tabuleiro com a frequência por lobby; verificar uma comparação que tenha só um tabuleiro sem a unidade; comparar média e distribuição antes de chamar uma composição de segura.

## Erros comuns e entrevista

Uma alternativa seria recalcular tudo a cada pergunta, mas isso repetiria trabalho. Contadores incrementais tornariam atualização rápida, com mais complexidade para janelas, retenção e mudanças das definições. Bootstrap por lobby é outra opção para intervalos, porém exige mais cálculo e escolhas de reamostragem para muitos grupos esparsos. A versão atual escolhe materialização limitada e uma fórmula explícita, com suas limitações documentadas.

Não chame uma unidade de indispensável porque quase sempre aparece: ela pode definir o próprio grupo. Não diga que o item causou a vitória, que mais patamares sempre melhora a sinergia, que disputa final revela toda a disputa durante o jogo, ou que um intervalo ausente significa composição ruim.

Explique em entrevista: por que materializar em vez de recalcular no chat? Como preservar grupos antigos ao mudar o algoritmo? Qual a diferença entre variação observada e efeito causal? Por que contar lobbies para incerteza? Como publicar sem deixar uma referência parcial? Por que uma prova de cálculo e de orquestração não comprova a qualidade estratégica do Gemini?
