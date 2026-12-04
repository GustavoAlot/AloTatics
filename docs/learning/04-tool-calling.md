# Tool calling: o modelo pede, o backend executa

## Conceito e problema

Function calling é uma saída em que o modelo escolhe uma função declarada e seus argumentos. Isso não executa código por si só. No AloTactics, uma pergunta sobre evolução precisa consultar períodos; uma pergunta sobre a última partida precisa do quadro final. O modelo escolhe a consulta, mas Python continua responsável pelos cálculos e pela autorização.

## Fluxo implementado

1. `/coach` envia uma pergunta com UUID para a conversa do perfil selecionado.
2. `modules/coach/service.py` carrega uma fotografia do dashboard e monta o contexto limitado.
3. `GeminiProvider.step` envia declarações de funções e desativa execução automática.
4. O modelo retorna, por exemplo, `get_match_snapshot({"recent_index": 1})`.
5. `modules/coach/tools.py` valida o nome e os argumentos, executa a consulta e registra `tool.1`.
6. O resultado volta ao Gemini. O modelo finaliza com `finish_coaching`, cujo contrato é `CoachAnswer`.
7. O backend valida as referências e salva a resposta junto às consultas reais. A tela permite abrir os argumentos e o JSON retornado.

```python
# Trecho do registro real: a ferramenta não recebe player_id nem URL.
class MatchArguments(StrictModel):
    recent_index: int = Field(ge=1, le=50, strict=True)
```

Arquivos principais: `apps/api/app/modules/coach/tools.py`, `infrastructure/gemini.py`, `modules/coach/schemas.py`, `modules/coach/service.py`, `modules/coach/router.py` e `apps/web/src/features/coach/coach-view.tsx`.

## Contratos e segurança

As quatro funções leem somente o dashboard já autorizado. Seus resultados contêm referência interna, escopo, dados e limitações. O executor nunca usa `eval`, despacho por nome global, SQL do modelo ou URL sugerida. Argumentos extras, inclusive outro `player_id`, são rejeitados. A resposta terminal é uma função de protocolo, não uma consulta ao jogo.

`grounded` exige uma referência de consulta bem-sucedida deste turno. `insufficient` permite explicar que faltam dados. Uma referência válida não prova que todos os números/frases estão certos: ainda precisamos de revisão e avaliações semânticas. A prova determinística aqui é de escopo, formato e origem da referência.

O SDK pode retornar várias chamadas numa rodada. Executamos as consultas localmente, de forma sequencial e limitada, e devolvemos seus resultados juntos. O conteúdo original do modelo preserva assinaturas opacas em memória para o próximo pedido; não mostramos seu raciocínio privado. Em generateContent, respostas de função usam `role=user`, embora um exemplo da documentação do SDK ainda usasse `tool` durante a implementação.

## Testar e experimentar

```powershell
.\.venv\Scripts\python.exe -m pytest apps/api/tests/test_coach.py apps/api/tests/test_gemini_sdk.py
.\.venv\Scripts\python.exe scripts/eval_coach.py
```

Os testes simulam apenas o modelo/transporte; as ferramentas e as métricas são reais. Experimente solicitar índice 0, enviar `player_id` como argumento, inventar uma referência, repetir um UUID e fazer o modelo pedir ferramentas para sempre. A execução deve falhar de maneira explícita e limitada.

Com uma chave configurada, `scripts/verify_coach.py` usa apenas a demo e pode consumir até o limite de etapas por envio. Uma repetição normal reutiliza o mesmo UUID. `--new-attempt` pede uma nova inferência deliberadamente; não é um retry escondido. Não rode testes live contra dados reais sem autorização.

## Alternativas, erros e limitações

Um prompt textual do tipo “use a ferramenta X” não é execução observável. Um framework também não substitui validação e autorização. Despachar funções Python automaticamente seria menos código, mas esconderia controles que estamos aprendendo a implementar.

Não acrescente busca de meta com respostas inventadas: faltam fontes/RAG. Não trate `rarity` como custo de compra; o backend não fornece esse mapeamento. Não peça para consultar ouro/vida por rodada no histórico final. A revisão manual encontrou exatamente esses exercícios inadequados, e levou às revisões do prompt. Os testes de replay não garantem que outro modelo deixará de cometer esses erros.

## Perguntas de entrevista

- Quem decide a consulta e quem autoriza sua execução?
- Como impedir que o modelo consulte outro jogador?
- Por que preservar o conteúdo nativo entre chamadas sem persistir assinaturas privadas?
- Qual a diferença entre JSON válido, referência existente e afirmação correta?
- Por que uma conversa pode consumir três chamadas, apesar de aparecer como uma resposta?
