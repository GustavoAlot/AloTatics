# Qualidade de coaching: contexto, fontes e tarefas verificáveis

## O problema real

Uma resposta válida em JSON pode continuar sendo rasa ou sugerir algo impossível. Encontramos esse caso numa resposta demo real: o texto explicava slow roll, mas o exercício pedia momentos de estabilização e juros que o histórico final não mostra. Um ID de fonte existente não corrigia essa falha de conteúdo.

O objetivo desta entrega é dar contexto útil ao modelo e restringir o campo de exercício a ações que o aplicativo suporta. Isso melhora o processo; não prova que toda frase do Gemini ficou correta.

## Conceitos e fluxo implementado

**Observação determinística:** em `analytics/observations.py`, Python conta unidades e registros de itens e calcula níveis finais. IDs e nomes de itens representam os mesmos registros: usamos o maior comprimento, não somamos as duas listas. Não classificamos carry, custo ou itens completos a partir disso.

**RAG nos Insights:** `diagnostics/service.py` verifica cache e disponibilidade, reserva a chamada, consulta uma vez o port `KnowledgeRetriever`, registra os trechos e monta o contexto final. O modelo recebe observações e textos separados. `source_ids` apontam para guias; `evidence_ids` apontam para dados pessoais observados. Sem recuperação, uma análise limitada aos dados finais continua possível, com aviso.

**Catálogo de exercícios:** `analytics/study.py` oferece revisar a amostra, inspecionar um quadro e comparar dois quadros quando os dados existem. O modelo escolhe um `exercise_id`; o backend valida e fornece o texto. No Coach, a pergunta precisa solicitar um exercício para receber opções. Há falsos negativos possíveis nessa regra conservadora, mas não tarefas livres nesse campo.

**Draft versus leitura:** `DiagnosisDraft` e `CoachAnswerDraft` representam a saída atual do modelo. `Diagnosis` e `CoachAnswer` continuam lendo respostas antigas. Assim mudamos o contrato de geração sem adulterar o histórico. Os prompts são versionados como diagnóstico `2.0.1` e Coach `3.2.0`. No Coach, o schema enviado também remove o campo de exercício quando o catálogo está vazio e restringe os IDs quando há opções; a validação independente permanece.

**Cache e auditoria:** antes de buscar ou gerar, um relatório válido em cache é reutilizado. A identidade da base/modelo/índice participa da chave, mas a contagem volátil da cota não. A reserva ocorre antes da busca para evitar gastar embeddings quando a geração está bloqueada. Um checkpoint registra o hash do contexto realmente enviado e a recuperação usada; o manifesto v2 mantém os leitores de registros v1. Cancelamentos e falhas não devolvem chamadas já reservadas.

## Referências e espera no chat

`evidence_ids` identifica uma consulta (`tool.1`); `source_ids` identifica um trecho (`hits[].id`) de `search_knowledge`. Uma busca vazia pode ter sido executada corretamente sem produzir evidência citável. Agora `coach/service.py` recompõe as opções da função terminal depois de cada lote de ferramentas, e `coach/tools.py` só anuncia IDs do turno atual. Um trecho real continua inválido se a resposta não referenciar a busca correspondente. O backend não corrige IDs adivinhando o que o modelo quis dizer.

Os hashes de contexto e schema são registrados por chamada, não apenas no início da conversa. A contagem de caracteres inclui as declarações reais. Quando uma referência é rejeitada, o log guarda uma categoria fixa escolhida pelo código, sem texto da pergunta, resposta inválida ou IDs recebidos. As falhas antigas não têm a informação necessária para reconstruir o argumento exato que foi recusado.

O intervalo entre chamadas vale para Coach e Insights. `retry_at` guarda a data UTC de liberação, combinando o intervalo restante e Retry-After quando fornecido. O frontend mostra uma contagem regressiva e mantém a pergunta, mas nunca a reenvia sozinho. Um resultado HTTP desconhecido verifica o UUID original; uma resposta já salva como falha exige um novo envio deliberado. Reabrir a conversa não renova a espera. Isso melhora o uso sem aumentar a cota nem devolver tentativas consumidas.

Veja [a verificação deste ajuste](../verification/coach-references-and-cooldown.md). Os testes reais do novo prompt executaram consultas, mas não chegaram à resposta final por esgotamento da sessão de teste; os casos controlados não substituem essa validação pendente.

## Testes e avaliação de conteúdo

`test_coaching_quality.py` e `test_quality_review.py` verificam o fluxo com provedores controlados: fonte inválida, outro set, busca indisponível, tarefa livre, tarefa incompatível, recusa de exercício, cache, cota e cancelamento. Os quatro testes novos do frontend verificam leitura de contratos antigos e atuais. Eles não medem a seleção real do Gemini nem sua compreensão.

Para avaliar a explicação, há onze casos em `app/data/evals/answer-quality-v1.json`. A revisão pergunta se a resposta é relevante, fundamentada, específica, executável e honesta sobre incerteza. O script prepara campos vazios; só registra avaliações explícitas com justificativa. Nenhuma nota de qualidade é preenchida automaticamente.

```powershell
# Use um JSON de resposta já salva, mantido no armazenamento privado:
.\.venv\Scripts\python.exe scripts/review_answer.py --case slow-roll-concept --answer-file .artifacts/resposta.json --output .artifacts/revisao-pendente.json
# Preencha assessment_template em um arquivo separado, com timestamp ISO UTC:
.\.venv\Scripts\python.exe scripts/review_answer.py --case slow-roll-concept --answer-file .artifacts/resposta.json --assessment-file .artifacts/avaliacao.json --output .artifacts/revisao.json
# Opcional: acrescente --compare-with .artifacts/revisao-anterior.json
```

Os hashes ligam a avaliação à resposta, pergunta e contexto. Não autenticam o avaliador. A comparação mostra critérios antes/depois e sinaliza contexto diferente; não produz uma pontuação calibrada.

## Alternativas e limitações

Somente reforçar o prompt já havia deixado passar o exercício inadequado. Expressões regulares sobre toda a resposta seriam frágeis com negações e paráfrases. O catálogo restringe o campo estruturado de tarefa; o texto explicativo ainda exige revisão. Usar outro modelo como juiz automaticamente acrescentaria consumo e seus próprios vieses; não foi necessário para implementar o primeiro processo explícito.

O quadro final não revela economia por rodada, compras, rerolls ou posicionamento. Dados ausentes não viram erros do jogador. Guias do PBE podem ensinar conceitos no live sem transformar números excepcionais em regras atuais. Nem similaridade vetorial nem fonte existente demonstram que uma frase foi interpretada corretamente.

## Experimentos e perguntas de entrevista

- Peça apenas uma explicação e confira que o catálogo do Coach fica vazio.
- Peça um exercício, depois tente um ID de tarefa por rodada: confirme a rejeição.
- Simule cota de embeddings esgotada: a análise conserva dados e explicita a ausência de textos.
- Altere um documento/índice e veja o relatório anterior ficar desatualizado, sem chamada automática.
- Compare uma resposta com a fonte correta mas interpretação errada: quais testes passam e qual critério manual falha?
- Como drafts separados preservam compatibilidade de dados antigos?
- Por que uma reserva anterior à recuperação e um checkpoint protegido contra cancelamento importam?
- Que evidência ainda falta antes de afirmar que a versão nova melhora a qualidade em geral?

Consulte os resultados realmente executados em [verificação](../verification/coaching-quality.md).

## Conversa natural versus relatório obrigatório — 07/12/2026

Um caso salvo perguntou se as composições eram do meta. A resposta citou bons resultados pessoais, chamou segundos lugares de vitórias e gerou notas sobre cinco partidas. A reformulação recebeu praticamente o mesmo relatório. O histórico anterior estava presente; o problema não era simplesmente ausência de memória. A validação de referências também tinha passado, demonstrando que referência existente não prova relevância ou correção da frase.

Encontramos uma causa concreta no contrato: consultar `get_recent_matches` forçava uma nota para cada jogo, mesmo sem pedido de revisão por partida. Agora esse formato é obrigatório apenas no recorte explicitamente solicitado; a conversa geral pode usar os dados e responder em texto proporcional. `reference_coverage` também informa que não há referência atual de meta implementada. O modelo precisa distinguir resultado pessoal, guia e comparação com meta, e responder à lacuna pertinente.

O prompt foi consolidado e a resposta passou a aparecer antes do resumo opcional. Contagens de colocações são calculadas em Python. Os testes verificam essas regras e a continuidade de uma reformulação. Três respostas reais da demo foram lidas e avaliadas explicitamente: ficaram mais relevantes, mas ainda apresentaram jargão, consultas redundantes e um exagero metodológico. Elas não autorizam afirmar que a qualidade estratégica está resolvida. Os exemplos anteriores eram de Set 19 real e os novos são de Set 13 fictício, portanto não formam um experimento controlado sobre o modelo.

Experimento: compare uma pergunta geral sobre composições com um pedido explícito de avaliar cinco partidas. Confira a diferença de apresentação sem alterar as cotas ou remover a exigência de evidências. Em entrevista, explique por que aumentar documentos/temperatura não corrige uma resposta que atende à pergunta errada e por que dados locais favoráveis não comprovam meta atual. Veja [ADR 0014](../decisions/0014-conversational-coaching.md) e [verificação](../verification/conversational-coach.md).
