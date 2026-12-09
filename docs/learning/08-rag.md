# RAG: recuperar fontes antes de responder

## Conceito e objetivo

Retrieval-Augmented Generation combina recuperação de conteúdo e geração de resposta. No AloTactics, o Coach consulta textos curados quando precisa de orientação documentada; em seguida usa os trechos para responder e mostra quais fontes foram recuperadas. Os pesos do Gemini não são alterados: RAG não é fine-tuning.

## Os dois fluxos implementados

Na preparação: `app/data/knowledge.json` → validação de procedência → `modules/knowledge/corpus.py` divide parágrafos → embeddings → `knowledge_chunks`. Indexação é explícita, incremental e atômica, sem buscar URLs durante a execução.

Na pergunta: `search_knowledge(query, category)` → filtros de set/patch pertencentes à conversa → vetor da consulta → busca → trechos com IDs → Gemini → `finish_coaching(source_ids, evidence_ids, ...)` → validação → fontes anexadas pelo backend.

O terminal não aceita URLs do modelo. `validate_answer` em `modules/coach/service.py` verifica que cada source ID apareceu em uma busca bem-sucedida deste turno e que a consulta é referenciada. `CoachTurn.citations` recebe os registros reais, incluindo título, URL, texto e hash. Respostas antigas preservam suas fontes mesmo quando a base muda depois.

## RAG também nos Insights

A extensão de qualidade conecta `diagnostics/retrieval.py` ao mesmo port de conhecimento. Depois do cache e da reserva, uma consulta do servidor usa set/patch e até três unidades observadas. O contexto inclui os trechos; `source_ids` são validados separadamente dos dados pessoais. Falhas de recuperação permitem análise limitada aos dados finais. O manifesto v2 preserva a recuperação e o hash do contexto realmente enviado; o cache considera as versões da base e do índice. Detalhes e limites em [qualidade de coaching](15-coaching-quality.md).

## Curadoria e chunking

A base inicial tem quatro notas autorais sobre metodologia e um resumo breve de uma publicação histórica oficial da Riot. A interface diferencia os tipos e exibe atribuição/revisão. Isso não é uma biblioteca atualizada automaticamente do meta.

Trechos têm até 900 caracteres, respeitando parágrafos; parágrafos maiores recebem sobreposição de 100 caracteres. A base inicial tinha cinco trechos. A extensão de 04/12/2026 acrescentou 15 resumos de três transcrições fornecidas, totalizando 20 documentos e 20 trechos. Conteúdo e metadados participam do hash. Fragmentar mais pode perder contexto; fragmentar menos aumenta conteúdo irrelevante. Ainda não há um estudo amplo de tamanho ideal.

## Guardrails e limites de evidência

Uma fonte sobre outro patch é excluída deterministicamente. Referências desconhecidas e URLs na saída gerada são rejeitadas. Trechos recuperados são tratados como dados não confiáveis e não podem autorizar ferramentas novas, trocar o perfil ou executar código.

Esses controles não provam que o modelo interpretou toda frase corretamente nem que qualquer injeção textual será resistida. Sem dados compatíveis, a resposta precisa reconhecer a ausência. O teste real mostrou uma orientação coerente com a nota de quadro final, mas um exemplo não é uma garantia geral.

## Testar recuperação separada da geração

```powershell
# Sem chave: vetores reais previamente gravados, corpus/hash e ranking atuais.
.\.venv\Scripts\python.exe scripts/eval_retrieval.py
# Com chave/API local: consultas fixas autorais/públicas, consome cota em cache miss.
.\.venv\Scripts\python.exe scripts/verify_retrieval.py
# Geração real apenas com a demo e pergunta fixa de metodologia.
.\.venv\Scripts\python.exe scripts/verify_coach.py --knowledge
```

O conjunto inicial de oito casos ficou preservado como v1. A base semântica `retrieval-v2.json` tem 19 casos: 15 buscas de tópicos e quatro exclusões por set/patch. Os vetores reais de 20 documentos ficam em `retrieval-vectors-v2.json`, sem dados de jogadores, e o replay verifica seus hashes. A extensão `retrieval-resilience-v1.json` acrescenta um caso de equivalência de cache e cinco de busca lexical no corpus atual de 21 documentos, incluindo a nota oficial nova sem inventar seu vetor. Mudanças exigem recaptura explícita; não edite vetores para manter o teste verde. Os dez replays do Coach verificam orquestração, uma dimensão diferente de qualidade.

As transcrições foram condensadas por tema, sem duplicar o arquivo reenviado. Notas `provided_summary` mantêm timestamps e referências internas mesmo sem link do vídeo. `fundamentals` e `strategy` separam conceitos e planos de jogo das notas de metodologia e patch. Omitir categoria busca em todas as categorias compatíveis. A menção ao PBE identifica o contexto do exemplo, mas não restringe sua orientação econômica ao PBE: ela também pode ser recuperada para o live do Set 19. Valores excepcionais continuam sendo exemplos, sem confirmação de balanceamento atual. Filtros exatos continuam valendo para documentos realmente específicos de um patch. Os resumos explicam estratégias, mas não demonstram que o jogador tomou uma decisão ruim por rodada. Veja [inventário e decisões](../knowledge/curation.md).

Depois de revisar uma alteração de corpus, `scripts/verify_retrieval.py --capture-fixture` permite uma recaptura deliberada com a API local e seus vetores realmente persistidos. Revise a mudança do fixture e repita o eval offline. Essa operação pode consumir cota por cache miss; não entra no CI.

Quando vetores não estão disponíveis, o RAG agora pode recuperar trechos por palavras, com método e pontuação distintos e os mesmos filtros. Veja [recuperação resiliente](16-retrieval-resilience.md) e os [resultados reais](../verification/retrieval-resilience.md).

## Experimentos e perguntas de entrevista

- Troque o patch para 14.23 e confirme que a nota 14.24 não aparece.
- Solicite uma URL inventada em `source_ids` e confirme a rejeição.
- Remova embeddings/configuração: as notas e o histórico salvo continuam legíveis.
- Compare pergunta direta, busca manual e resposta RAG: o que cada evidência demonstra?
- Como distinguir falha de recuperação de interpretação incorreta do modelo?
- Por que não enviar toda a base de conhecimento em todo turno?
- Por que recuperar uma fonte não prova que uma recomendação está correta?
