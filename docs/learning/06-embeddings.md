# Embeddings: transformar texto em vetores comparáveis

## Conceito e utilidade

Um embedding é uma representação numérica produzida por um modelo. Textos com significados relacionados podem ficar próximos nesse espaço, mesmo usando palavras diferentes. Na Fase 4, isso permite encontrar uma nota de estudo relevante sem mandar toda a base ao Coach.

Não é uma resposta textual nem uma prova de verdade. O vetor não substitui o documento, a procedência ou os filtros. Uma pergunta sobre outro patch pode ser semanticamente próxima de uma nota antiga; o backend deve excluí-la antes da busca.

## Implementação real

`modules/knowledge/providers/gemini.py` usa o SDK Google Gen AI com `GEMINI_EMBEDDING_MODEL` e `EMBEDDING_DIMENSIONS`. O exemplo verificado é `gemini-embedding-001` com 768 dimensões. Documentos usam `RETRIEVAL_DOCUMENT`; perguntas usam `RETRIEVAL_QUERY`. Esses nomes orientam o modelo para tarefas complementares de recuperação.

```python
contents = [
    types.Content(role="user", parts=[types.Part.from_text(text=text)])
    for text in texts
]
```

Esse detalhe foi importante: no SDK instalado, passar apenas uma lista de strings agrupava os textos em um único conteúdo. Um teste de transporte flagrou a divergência antes de indexar dados reais. Agora verificamos um vetor por trecho.

O adapter valida quantidade, dimensão, valores finitos e norma não nula. A aplicação normaliza cada vetor para comprimento 1. `modules/knowledge/service.py` valida novamente antes de persistir; um lote inválido não publica um índice parcial.

## Contexto, custo e privacidade

Indexar envia os textos curados, não partidas do usuário. Buscar envia a consulta escrita; ela pode conter dados que a pessoa digitou e segue os termos do provedor. Chaves continuam no backend. Cada batch/query realmente enviado consome a cota local de embeddings, separada da cota de geração do chat. Tokens só são registrados se fornecidos; nos testes reais de embeddings eles ficaram ausentes.

O cache guarda hash da consulta e vetor por 24 horas, sem texto livre. Modelo, dimensão e tarefa fazem parte da compatibilidade. Alterar o modelo ou dimensão exige reindexar; nunca compare vetores de espaços diferentes, mesmo com comprimentos iguais.

## Testar e experimentar

```powershell
.\.venv\Scripts\python.exe -m pytest apps/api/tests/test_embedding_sdk.py apps/api/tests/test_knowledge.py
.\.venv\Scripts\python.exe scripts/eval_retrieval.py
```

Os testes usam vetores controlados apenas para contratos, ou um fixture explicitamente gravado de embeddings reais de textos públicos/autorais. O fixture não é um modelo local: ele reproduz consultas conhecidas. Já a aplicação usa embeddings reais do provedor quando configurada.

Experimente trocar a dimensão e verificar que o índice anterior deixa de estar pronto; gerar um vetor todo zero/NaN e confirmar rejeição; repetir a mesma busca e observar que não ocorre outra chamada; reescrever uma consulta e comparar a ordenação real.

## Alternativas e limites

Poderíamos executar um modelo local, mas adicionar download/runtime só para evitar uma integração já disponível aumentaria a dependência neste ambiente. Poderíamos usar palavras-chave, mas isso seria outra técnica e precisaria ser apresentada como tal. Não treinamos nem ajustamos pesos de modelo aqui.

## Perguntas de entrevista

- Por que consulta e documento têm tarefas diferentes?
- Por que a mesma dimensão não torna dois modelos compatíveis?
- Como normalização, cache e validação entram no fluxo?
- Que evidência prova que os vetores de um teste vieram de uma chamada real?
