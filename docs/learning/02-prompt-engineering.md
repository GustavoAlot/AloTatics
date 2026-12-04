# Prompt Engineering — instruções com evidências e limites

## 1. O que é

Prompt engineering é projetar instruções, contexto e formato para uma tarefa específica. Aqui, o objetivo não é criar um personagem convincente: é produzir uma leitura pós-partida fundamentada em evidências fornecidas e com limites explícitos.

## 2. Qual problema resolve

Sem escopo claro, o modelo pode usar conhecimento interno desatualizado, atribuir causas a dados ausentes ou inventar uma narrativa. O prompt estabelece o papel educacional, a separação entre observação e hipótese e o contrato esperado para o diagnóstico.

## 3. Como as partes se organizam

O arquivo `apps/api/app/modules/diagnostics/prompt.py` define:

```python
PROMPT_ID = "player-diagnosis"
PROMPT_VERSION = "1.0.0"
```

A instrução de sistema contém a tarefa, idioma, restrições de evidência e formato. O conteúdo da chamada é um JSON produzido por `build_context`, com um catálogo de evidências e limitações. O schema vai em um campo próprio da configuração do SDK.

Dados recuperados de uma API não ganham autoridade de instrução por aparecerem nesse JSON. Um nome de trait ou texto dentro de um valor deve ser tratado como dado, inclusive se parecer um comando.

## 4. Onde está implementado

- `modules/diagnostics/prompt.py`: identidade, versão e instrução.
- `modules/diagnostics/context.py`: catálogo selecionado e fingerprint.
- `infrastructure/gemini.py`: separação entre `system_instruction`, `contents` e schema.
- `modules/diagnostics/validation.py`: regras determinísticas complementares.
- `modules/diagnostics/service.py`: uma chamada explícita e persistência de metadados.

Os caminhos acima são relativos a `apps/api/app`.

## 5. Regras concretas do diagnóstico

O prompt exige português brasileiro, aritmética já calculada pelo backend, referências a IDs existentes, hipóteses condicionais e distinção entre dados fictícios e reais. Ele proíbe fontes externas inventadas e causas atribuídas a gastos/rerolls/posicionamento por rodada, que não estão disponíveis.

O modelo pode deixar listas vazias quando não houver base para um ponto forte ou fraco. Isso evita forçar conclusões só para preencher cards. Recomendações devem ser exercícios ou investigações educacionais fora da partida.

## 6. Como testar

```powershell
.\.venv\Scripts\python.exe -m pytest apps/api/tests/test_diagnosis.py
```

Os testes conferem catálogo limitado, ausência de identificação direta, cache/fingerprint, referências desconhecidas e limites de amostra. Eles não provam que qualquer tentativa de prompt injection será resistida por qualquer modelo.

## 7. Versionamento e experimentos

O relatório registra ID e versão do prompt. O cache inclui também o texto efetivo e o schema, então uma alteração não reutiliza silenciosamente um relatório de outro contrato, mesmo se alguém esquecer de atualizar a versão. Ainda assim, atualize a versão quando mudar o comportamento pretendido.

Experimentos sugeridos:

1. Em uma alteração local controlada, peça respostas mais curtas e atualize `PROMPT_VERSION`. Compare tamanho, clareza e tokens efetivamente informados.
2. Remova uma regra apenas em uma cópia de teste e examine o tipo de erro que pode surgir. Não publique essa cópia.
3. Introduza um texto hostil em um valor de fixture de teste. Verifique que o produto não oferece ferramentas ao modelo e que a saída continua passando pelas mesmas regras de contrato e referências.
4. Tente citar `invented.round_economy` em uma resposta controlada: o backend rejeita independentemente da qualidade do prompt.

Use testes simulados para comparar mecanismos sem consumir cota. Uma mudança de prompt não deve ser chamada de melhoria sem critérios e observações.

## 8. Alternativas

Poderíamos interpolar toda a aplicação numa string ou introduzir templates/frameworks complexos. Um módulo versionado é suficiente para uma tarefa. Exemplos no prompt também podem ajudar em certos casos, mas aumentam contexto e podem induzir cópia indevida; não foram necessários para a primeira versão validada.

## 9. Limitações e erros comuns

- Prompt não é controle de acesso. A rota privada, o orçamento, o schema e a ausência de ferramentas são controles em código.
- Dizer “não invente” não prova que o modelo obedeceu; o usuário precisa poder inspecionar as evidências.
- Acrescentar todo o histórico pode aumentar custo e ruído sem melhorar a resposta.
- Pedir confiança numérica pode produzir uma probabilidade sem calibração. Utilizamos categorias com teto conservador por amostra.
- Prompts não fornecem conhecimento atualizado de um patch que não foi enviado. RAG continua sendo uma etapa futura.

## 10. Perguntas de entrevista

- **Por que separar instrução e dados?** Para manter a tarefa e as restrições estáveis e tratar conteúdo externo como dado não confiável.
- **O que acontece se o modelo ignorar o prompt?** Não recebe ferramentas; o retorno passa por schema, referência e limites, podendo ser rejeitado. Isso não elimina todos os erros semânticos.
- **Como comparar versões?** Registrar versão/modelo/contexto e observar respostas, validade, fundamentação e consumo. Ainda não existe um benchmark amplo de coaching.
- **Como evitar cache enganoso?** Incluir conteúdo real do prompt, contrato, seleção de evidências e modelo na identidade do contexto e mostrar relatórios antigos como desatualizados.

Referências: [structured outputs](https://aistudio.google.com/docs/structured-output), [SDK e instruções de sistema](https://googleapis.github.io/python-genai/).
