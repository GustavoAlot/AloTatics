# Structured Outputs — JSON válido é só uma das camadas

## 1. O conceito

Structured outputs orientam o modelo a produzir dados conforme um schema, em vez de texto livre que precisaríamos interpretar com regras frágeis. No AloTactics, a interface precisa de seções e referências previsíveis para exibir um diagnóstico.

## 2. O problema que resolve

Uma resposta em Markdown pode omitir campos ou misturar observações, hipóteses e recomendações. Um contrato permite detectar uma resposta incompatível antes de publicar cards parcialmente preenchidos ou dados incorretamente tipados.

## 3. O contrato implementado

`apps/api/app/modules/diagnostics/schemas.py` define `Diagnosis`, `Finding`, `Hypothesis`, `Recommendation` e `TrainingTask`. Campos extras são proibidos, textos/listas têm limites e todas as recomendações precisam referenciar evidências.

Trecho do contrato real:

```python
class Finding(StrictModel):
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=700)
    evidence_ids: list[str] = Field(min_length=1, max_length=5)
    confidence: Confidence
```

Hipóteses restringem confiança a `limited`. Exercícios têm duração sugerida entre 5 e 60 minutos. Listas de conclusões podem ficar vazias; o produto não exige inventar três pontos fortes.

## 4. Onde está o fluxo

1. `Diagnosis.model_json_schema()` vai ao SDK como `response_json_schema`.
2. `GeminiProvider` retorna texto e metadados, sem acoplar o domínio aos tipos do SDK.
3. `validate_diagnosis` chama `Diagnosis.model_validate_json`.
4. Regras de negócio verificam IDs de evidência, URLs e força permitida da amostra.
5. O serviço persiste apenas um diagnóstico validado.
6. `apps/web/src/features/diagnostics/contracts.ts` valida novamente o contrato HTTP com Zod.

Pedir um schema ao provedor não dispensa validar na fronteira da aplicação.

## 5. Formato, referências e verdade factual

São três perguntas diferentes:

- **Formato:** os campos e tipos estão corretos?
- **Referências:** os IDs citados existem no contexto fornecido?
- **Semântica:** a afirmação representa corretamente o conteúdo dessas evidências?

As duas primeiras têm verificações determinísticas implementadas. A terceira não é garantida apenas por essas verificações. Um modelo ainda pode citar uma métrica real e descrevê-la incorretamente. Por isso exibimos os dados, limitações e a distinção entre hipótese e observação; avaliações mais amplas permanecem no roadmap.

O teto de confiança usa o menor tamanho de amostra entre as referências: abaixo de cinco, `limited`; abaixo de vinte, no máximo `moderate`; a partir disso, no máximo `strong`. Isso não é uma estimativa estatística de probabilidade nem prova de causalidade. O backend só reduz a confiança proposta, não a promove automaticamente.

## 6. Como testar

```powershell
.\.venv\Scripts\python.exe -m pytest apps/api/tests/test_diagnosis.py apps/api/tests/test_gemini_sdk.py
```

Há casos para JSON inválido, referência inexistente, URL externa, saída truncada, bloqueio, ausência de uso informado, falha/timeout, orçamento persistido, preservação do relatório e contrato HTTP real do SDK com transporte simulado.

Testar o adapter com o SDK real e rede simulada detecta erros de serialização/cabeçalho que um mock genérico de “retorna um texto” não detectaria.

## 7. Experimentos

1. Troque `confidence` por um valor fora do enum num retorno de teste: Pydantic deve rejeitar.
2. Use um ID inexistente mantendo o JSON válido: a regra de evidências deve rejeitar.
3. Use confiança `strong` citando uma única partida: o backend deve reduzir para `limited`.
4. Simule `MAX_TOKENS`: o consumo informado pode ser salvo, mas o texto parcial não vira relatório.
5. Gere um relatório válido e depois provoque uma falha. A tela deve preservar o anterior e mostrar a falha separadamente.

## 8. Alternativas

Extrair campos com regex ou confiar somente num prompt de “responda JSON” seria mais frágil. Tool calling também oferece argumentos estruturados, mas representa uma decisão de chamar uma função; não é necessário para este retorno de diagnóstico. Essa diferença será explorada na Fase 3.

## 9. Limitações e erros comuns

- Confundir validação Pydantic com avaliação de qualidade factual.
- Fazer retries invisíveis até sair um JSON: consumiria cota e esconderia falhas. Esta versão faz uma chamada e falha explicitamente.
- Substituir o resultado inválido por um exemplo e apresentá-lo como inferência real.
- Publicar texto truncado com metadados de sucesso.
- Calcular tokens ausentes como zero ou inventar o custo cobrado.
- Deixar o modelo definir a origem `demo/riot`: essa proveniência é determinada pelo backend.

## 10. Perguntas de entrevista

- **Como validamos a resposta?** Schema no provedor, Pydantic no backend, referências/regras de negócio e Zod no cliente.
- **Isso resolve alucinações?** Reduz falhas de estrutura e citações inexistentes, mas não garante toda a semântica. Precisamos de evidências visíveis e avaliações específicas.
- **Como lidar com retorno inválido?** Registrar somente metadados seguros, preservar o último relatório e informar a falha. Sem loops ilimitados ou fallback fictício.
- **Structured output é function calling?** Não. Aqui o JSON é o produto final. Function calling representa uma solicitação de operação que o backend deverá autorizar e executar.

Referências: [Google structured outputs](https://aistudio.google.com/docs/structured-output), [Pydantic](https://docs.pydantic.dev/latest/concepts/models/), [SDK oficial](https://googleapis.github.io/python-genai/).
