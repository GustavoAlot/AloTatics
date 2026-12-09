# Como os números viram uma resposta útil

Uma camada semântica dá nomes e significados limitados aos dados calculados.
Aqui ela ajuda o modelo a entender quem recebeu itens de dano e quem recebeu
defesa. Ela não treina o Gemini nem mede dano que a Riot não enviou.

O fluxo implementado é: quadros finais salvos → regras Python de equipamento →
grupos com resultados e tamanho de amostra → consulta do Coach → interpretação
do modelo. `players/item_roles.py` contém as regras; `meta/contexts.py` produz os
grupos; `meta/read_models.py` acrescenta nomes revisados; `coach/prompt.py` explica
como consultar e interpretar. Os cálculos continuam fora da LLM.

Por exemplo, Ahri com três itens ofensivos e Kai'Sa com um tornam-se candidatas
a carry principal e secundária. Neeko com três itens defensivos vira candidata
a tanque. Se duas unidades empatam em itens ofensivos, ambas continuam candidatas;
o código não usa ordem alfabética para inventar um vencedor. As regras ignoram
itens desconhecidos, e uma unidade pode aparecer em mais de um papel. As taxas
dos grupos descrevem associação com resultados, não efeito causal dos itens.

O teste com cenário próprio está em `test_meta_semantics.py`. Experimente trocar
os itens, empatar duas unidades ou usar um ID desconhecido. Confira como mudam
os grupos sem chamar o Gemini. Uma alternativa seria treinar um classificador,
mas faltam rótulos de papéis reais; regras pequenas são mais fáceis de explicar
e corrigir neste MVP.

O RAG resolve outra parte: recupera textos conceituais. Um índice parcial agora
combina as posições da busca vetorial e da busca por palavras, em vez de comparar
pontuações incompatíveis. Os embeddings continuam separados das estatísticas.
O teste em `test_knowledge.py` remove um documento do índice e confirma que os
vetores existentes e o texto ainda podem ser consultados, sem inventar um vetor.

Erros comuns: confundir três registros de itens com três itens completos; tratar
a âncora de composição como carry; usar rarity como custo; dizer que uma média
melhor prova que o item causou a vitória; afirmar que testes simulados medem
qualidade da conversa real. A [lista de perguntas](../verification/coach-mvp-questions.md)
separa os contratos testáveis da revisão manual das respostas.

Para entrevista: por que preservar empates? Quando uma heurística é suficiente?
Como versionar uma regra que altera agregados? Por que usar a mesma amostra nas
comparações? Por que testar o backend não garante que o modelo respondeu bem?
