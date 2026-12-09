# 16 — Recuperação de conhecimento com cache e alternativa local

## Definição e objetivo

RAG recupera textos relevantes antes da geração. Embeddings ajudam a encontrar ideias parecidas; correspondência lexical procura palavras compartilhadas. Ambos podem alimentar o mesmo fluxo RAG, mas têm critérios e limitações diferentes. O objetivo desta mudança é aproveitar os textos aprovados mesmo quando não há cota para criar um vetor de consulta.

## Fluxo real e arquivos

`knowledge/service.py` filtra set, patch e categoria antes da recuperação. Com índice completo, configuração disponível e vetor de consulta em cache ou obtido normalmente, usa os vetores reais. Se isso não estiver disponível, `knowledge/lexical.py` compara os chunks atuais com a pergunta, pondera palavras mais raras e o título e limita a quantidade de resultados. Não busca na internet nem chama outro modelo.

```text
pergunta + escopo → textos elegíveis → busca por vetores
                                      ↓ indisponível ou sem resultado
                              correspondência local de palavras
                                      ↓
                           trechos + método + limites → IA
```

O resultado lexical tem `similarity=null`, `lexical_score` separado, `model=null` e `dimensions=0`. A falha anterior continua registrada e contando na cota. O modelo deve interpretar os trechos, sem tratar qualquer pontuação como probabilidade de verdade. Os IDs das citações continuam resolvidos pelo backend a partir dos resultados efetivamente usados.

`knowledge/queries.py` define a equivalência do cache: `"  SLOW  roll "` e `"slow roll"` usam a mesma chave. Acentos, pontuação, números e ordem continuam significativos. `repository.py` reaproveita uma chave antiga exata sem renovar sua data original. Guardar hashes não permite descobrir todas as grafias das consultas antigas. A expiração de 24 horas, o limite de 256 registros e a separação por modelo/dimensão permanecem.

`analytics/observations.py::select_query_units` escolhe até três identificadores para a consulta de Insights pelos itens registrados, estrelas e presença em quadros distintos. É uma prioridade de observação, não uma identificação de carry nem inferência de custo. Os dados gravados não são reordenados ou reescritos.

## Problema encontrado no teste real

O prompt dizia que o catálogo de exercícios estava vazio, mas o schema da função ainda anunciava todos os IDs. O Gemini escolheu um deles e o backend rejeitou a resposta. `coach/tools.py::declarations` agora remove esse campo quando não há opções e restringe os IDs nos outros casos; `coach/service.py` envia e registra o schema correspondente. A validação continua ativa. Depois disso, uma nova explicação real de slow roll foi salva com fonte e sem exercício. Nenhuma chamada foi refeita automaticamente.

## Verificação e limites

`test_retrieval_resilience.py` verifica cache após reinício, preservação da expiração antiga, diferenças significativas da pergunta, falha do provedor com reserva mantida, fonte nova sem vetor e exclusão por set. Os testes do Coach verificam o schema recebido pelo provedor e a rejeição independente de exercícios incompatíveis.

O replay sem credenciais cobre 20 documentos com vetores reais gravados e 21 documentos na alternativa lexical, com hashes conferidos. A nota oficial nova ainda não tem vetor; o teste não o inventa. Uma análise real de Insights também usou a alternativa lexical porque a cota de embeddings estava esgotada. A explicação real do Coach reutilizou um vetor de consulta válido do cache. Isso demonstra esses caminhos, não qualidade geral da IA.

## Alternativas, erros comuns e experimentos

- Usar só vetores melhora a cobertura de paráfrases, mas depende do índice e da disponibilidade do provedor. Busca híbrida exigiria avaliar uma combinação de rankings; não foi implementada.
- Remover acentos ou números da chave de embeddings pode unir perguntas diferentes. Na correspondência lexical a normalização serve apenas ao ranking; o texto recuperado e sua identidade são preservados.
- Aumentar cota, simular vetores ou dar uma similaridade falsa ocultaria o problema. A alternativa local registra seu próprio método.
- Uma fonte recuperada ou um schema válido não prova que uma frase está correta. A revisão semântica continua necessária.
- Experimente mudar apenas espaços/maiúsculas: deve haver cache hit. Troque `2-1` por `2-2`: a chave precisa mudar.
- Desative embeddings e pesquise missões prismáticas no Set 19. Repita com Set 13: a nota específica não pode entrar.

## Perguntas de entrevista

1. Por que a alternativa lexical também pode participar de um RAG?
2. Por que não somar sua pontuação diretamente à similaridade de cosseno?
3. Como preservar a expiração ao migrar uma chave sem armazenar o texto da pergunta?
4. Por que o schema enviado ao modelo também deve refletir as permissões do turno?
5. O que os testes com vetores gravados demonstram e o que depende de avaliação real?

Veja [ADR 0011](../decisions/0011-resilient-curated-retrieval.md) e [resultados reais](../verification/retrieval-resilience.md).
