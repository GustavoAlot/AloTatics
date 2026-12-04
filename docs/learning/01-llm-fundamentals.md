# LLMs na prática — a primeira inferência do AloTactics

## 1. O que é um LLM

Um Large Language Model gera sequências de tokens a partir de um contexto. Ele pode interpretar padrões e produzir explicações, mas sua resposta não é uma consulta garantida a um banco de fatos. Fluência não comprova exatidão.

No AloTactics, o modelo não joga, não observa partidas em andamento e não busca informações sozinho. Faz uma interpretação pós-partida de dados selecionados pelo backend.

## 2. Qual problema resolve

Já calculamos métricas precisamente. Falta transformar esses dados em uma leitura útil: o que observar, quais hipóteses investigar e o que estudar. O LLM ajuda nessa interpretação em português; ele não substitui os cálculos ou passa a conhecer decisões intermediárias que a Riot não forneceu.

## 3. Como funciona o fluxo implementado

1. `build_dashboard` calcula estatísticas e aplica filtros de fila, set e patch.
2. `build_context` prepara evidências limitadas e remove identificadores diretos.
3. O serviço verifica cache, disponibilidade, orçamento local e cooldown.
4. O SDK oficial envia instrução, contexto e schema ao Gemini.
5. A resposta é validada e suas referências são conferidas.
6. Um relatório válido e metadados reais são persistidos e exibidos em Insights.

Isso é um workflow de geração com uma chamada explícita. Não é um agente: o modelo não escolhe ferramentas nem controla um loop de ações.

## 4. Onde está no projeto

| Arquivo | Papel |
| --- | --- |
| `apps/api/app/infrastructure/gemini.py` | Integração direta com o SDK; modelo vem de configuração |
| `apps/api/app/modules/diagnostics/context.py` | Seleção de dados e identidade do contexto |
| `apps/api/app/modules/diagnostics/service.py` | Cache, uma chamada, validação e preservação do último relatório |
| `apps/api/app/modules/diagnostics/schemas.py` | Contratos de saída e de consumo |
| `apps/web/src/features/diagnostics/diagnosis-view.tsx` | Exibição do diagnóstico, referências e execução |

Trecho real do adapter:

```python
response = await self.get_client().aio.models.generate_content(
    model=self.settings.gemini_chat_model,
    contents=context,
    config=types.GenerateContentConfig(
        system_instruction=system,
        response_mime_type="application/json",
        response_json_schema=schema,
        max_output_tokens=self.settings.ai_max_output_tokens,
        tools=[],
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        thinking_config=types.ThinkingConfig(include_thoughts=False),
    ),
)
```

## 5. Tokens, contexto e inferência

Tokens são unidades utilizadas pelo modelo; não correspondem necessariamente a palavras ou caracteres. A janela de contexto limita o que cabe em uma chamada. O modelo recebe apenas o contexto daquela operação; não recebe automaticamente todo o banco ou histórico de conversas do produto.

O limite local de caracteres é uma proteção de tamanho, não uma contagem de tokens. `max_output_tokens` limita a saída solicitada ao provedor. Os números de consumo vêm de `usage_metadata`; não os estimamos contando palavras.

Entrada, saída, processamento interno e total podem ter regras de contabilização diferentes. Campos não informados ficam `null`. Não inventamos custo financeiro a partir de uma suposição de plano/modelo.

Inferência é a geração usando o modelo existente. Não fizemos treinamento ou fine-tuning. Isso não altera os termos do provedor: o serviço gratuito do Google pode utilizar os conteúdos enviados para melhoria dos serviços.

## 6. Como testar

Sem credenciais:

```powershell
.\.venv\Scripts\python.exe -m pytest apps/api/tests/test_diagnosis.py apps/api/tests/test_gemini_sdk.py
```

O primeiro arquivo usa um provedor controlado; o segundo executa o SDK real com transporte HTTP simulado. Isso verifica a fronteira da integração, sem inferência externa.

Com uma chave configurada conscientemente no backend, o comando abaixo usa somente um perfil fictício e pode consumir cota se não houver cache:

```powershell
.\.venv\Scripts\python.exe scripts/verify_diagnosis.py --profile demo-luna
```

## 7. Alternativas

Outro provedor poderia implementar o mesmo protocolo, mas não criamos adapters sem uso. Um modelo local também seria possível, com requisitos próprios de memória, desempenho e qualidade; ele não foi implementado. Um framework de agentes não é necessário para compreender ou executar esta chamada direta.

## 8. Limitações e erros comuns

- O modelo pode produzir uma afirmação errada mesmo com JSON válido e IDs reais de evidência.
- Uma associação de nível/colocação não comprova decisões de economia.
- Uma instrução para “ser preciso” não substitui validação e controle de acesso.
- Cache é reutilização de um relatório, não uma nova inferência nem memória do modelo.
- A cota gratuita depende do projeto e do modelo; o backend não consegue inferir o plano de cobrança pela chave.
- Tokens de raciocínio, quando informados, são contadores. O produto não mostra raciocínio interno privado.

## 9. Experimentos

1. Solicite o mesmo diagnóstico duas vezes e observe `cached`: a segunda consulta pode reutilizar o relatório, mantendo o consumo original na tela.
2. Altere a amostra e compare os grupos/evidências. A primeira solicitação de outro contexto pode gerar nova inferência.
3. Desative `ENABLE_AI_GENERATION`, reinicie a API e leia um relatório já salvo. Métricas e relatórios continuam acessíveis; nova geração fica indisponível.
4. Nos testes, troque o provedor por uma falha/timeout e observe que o relatório válido não é sobrescrito.

O registro de uma execução real está em `docs/verification/phase-2.md`. Uma medição de latência não constitui benchmark.

## 10. Perguntas de entrevista

- **O que o LLM calcula?** Neste projeto, ele interpreta. Média, taxas e grupos são calculados deterministicamente antes da chamada.
- **Qual a diferença entre contexto e memória?** O contexto é o conteúdo enviado naquela chamada. Persistência de relatório/cache é uma responsabilidade nossa; conversa e memória do coach são fases futuras.
- **Por que controlar tokens e chamadas?** Para limitar tamanho, latência e consumo de cota. O SDK tem retries por padrão; configuramos uma tentativa para manter uma ação igual a no máximo uma chamada.
- **Como sei o que foi enviado?** O código do catálogo mostra a seleção; testes conferem ausência de nomes, PUUID, IDs e timestamps. Não registramos prompts completos em logs.
- **Por que isso ainda não é um agente?** Não há decisão de ferramentas, execução autônoma de ações ou loop controlado pelo modelo.

Referências: [SDK oficial](https://googleapis.github.io/python-genai/), [modelos](https://aistudio.google.com/docs/models), [preços](https://aistudio.google.com/docs/pricing), [termos](https://aistudio.google.com/docs/terms#unpaid-services).
