# Busca vetorial, cosseno e pgvector

## Problema resolvido

Depois de gerar vetores, precisamos selecionar trechos próximos de uma consulta. `modules/knowledge/repository.py` oferece a mesma regra de escopo para duas implementações: cosseno exato local em SQLite e ordenação nativa com pgvector em PostgreSQL.

Para vetores normalizados, o produto escalar mede similaridade de cosseno. Valores maiores indicam maior proximidade nessa representação. Isso não equivale à probabilidade de o documento responder corretamente à pergunta.

## Como o AloTactics busca

1. `modules/knowledge/service.py` seleciona os documentos compatíveis com categoria, set e patch.
2. O repositório restringe modelo, dimensão, versão de chunking e hash do documento.
3. A consulta é vetorizada ou recuperada do cache.
4. Os candidatos são ordenados por proximidade; retornamos até três por padrão, sujeitos ao limiar configurado.

```python
# PostgreSQL: operadores do pgvector via SQLAlchemy, sem SQL livre do modelo.
distance = KnowledgeChunkRow.embedding.cosine_distance(vector)
```

No PostgreSQL, similaridade é `1 - distância de cosseno`. No SQLite usamos produto escalar dos vetores normalizados. Empates usam o ID para manter ordenação determinística. O campo vetorial é nativo no PostgreSQL e JSON no SQLite; isso preserva o desenvolvimento local sem Docker.

## Filtros são regras, não sugestões

A nota histórica de 14.24 exige Set 13 e patch 14.24 explícitos. Set 14, patch 14.23 ou patch não selecionado não podem recuperar essa nota, por maior que seja a proximidade semântica. Notas de metodologia geral não prometem mudanças de balanceamento e podem atender outros recortes.

Resultados carregam título, fonte, trecho, hash, escopo e score. O limiar 0,55 é uma escolha inicial configurável, sem calibração universal. Um resultado vazio deve ser mostrado como ausência de evidência, sem substituir por texto inventado.

## Testes e evidência

`test_knowledge.py` verifica filtros, isolamento por modelo/dimensão, alteração de hashes e exclusão de vetores irrelevantes. O teste PostgreSQL de ranking fica marcado como ignorado sem `TEST_DATABASE_URL`. A migração/DDL não comprova execução num servidor; Docker/PostgreSQL não estavam disponíveis localmente. Compose e CI estão preparados com pgvector.

`scripts/eval_retrieval.py` executa oito casos com vetores reais gravados de cinco documentos e consultas fixas. Todos passaram localmente, mas a base minúscula não representa desempenho em milhares de páginas ou consultas abertas.

## Alternativas, experimentos e entrevista

Não criamos HNSW/IVFFlat: a busca exata é suficiente para cinco trechos e evita medir um índice aproximado sem necessidade. Um serviço vetorial externo adicionaria operação e hospedagem antes de existir uma carga que o justificasse.

Experimente reduzir `top_k`, aumentar o limiar, selecionar outro patch e editar um documento sem reindexar. Observe separadamente redução de resultados, incompatibilidade de escopo e invalidação de conteúdo.

Explique numa entrevista: por que filtrar antes de ranquear; quando um índice aproximado seria útil; como comparar SQLite/pgvector com tolerância numérica; por que score vetorial não é confiança na resposta.
