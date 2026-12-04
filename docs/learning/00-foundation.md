# Fase 0 — Uma base confiável para engenharia de IA

## O que estamos aprendendo e qual problema isso resolve

Uma aplicação de IA continua sendo um sistema de software. Antes de introduzir um modelo probabilístico, precisamos saber quais dados entram, quais contratos saem, como detectar falhas e o que realmente conseguimos observar. Esta fase estabelece essa base. **Ainda não existem chamadas a LLM, RAG, agentes ou diagnósticos.**

O objetivo é evitar que uma falha de configuração ou rede seja confundida com um problema do modelo. Isso também torna possível testar o produto sem chaves e sem custo de inferência.

## Como o fluxo funciona no AloTactics

1. Next.js entrega a página inicial e o workspace em português.
2. O componente `ApiStatus` consulta `GET /health` com timeout de cinco segundos.
3. FastAPI lê configurações validadas por Pydantic e responde com um contrato tipado.
4. O frontend valida o JSON em tempo de execução. TypeScript sozinho não valida uma resposta externa.
5. Em falhas, a interface explica que a API está indisponível e permite tentar novamente.
6. Cada requisição processada pela aplicação recebe um ID; os logs registram somente metadados seguros.

## Onde está implementado

| Conceito | Arquivo |
| --- | --- |
| Configuração validada e origens permitidas | `apps/api/app/core/config.py` |
| Contrato de saúde | `apps/api/app/api/health.py` |
| Fábrica de aplicação, erros e logs | `apps/api/app/main.py` |
| Validação da resposta HTTP | `apps/web/src/features/activity/api.ts` |
| Timeout, carregamento, falha e nova tentativa | `apps/web/src/shared/components/api-status.tsx` |
| Testes sem serviços externos | `apps/api/tests/` |
| Verificação HTTP de processos reais | `scripts/smoke.py` |

Exemplo real do backend:

```python
class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    service: str
    version: str
    environment: Literal["development", "test", "production"]
    data_provider: Literal["demo"]
    phase: Literal[0] = 0
```

Pydantic define valores aceitos e valida o contrato. Essa resposta é gerada por código determinístico. Na Fase 2, aplicaremos validação de schemas à saída de um LLM, mas um JSON válido **não garante** que as afirmações do modelo sejam verdadeiras. Formato e fundamentação são propriedades diferentes.

## Como testar e experimentar

Execute, na raiz:

```powershell
.\.venv\Scripts\python.exe -m pytest apps/api
```

Com os dois servidores iniciados:

```powershell
python scripts/smoke.py
```

Experimentos curtos:

1. Abra `/overview` com a API ativa. Pare o backend e pressione o botão de verificar conexão. Observe o estado de falha; reinicie o backend e tente novamente. A interface não inventa dados quando perde a conexão.
2. Copie `.env.example` para `.env`, altere `CORS_ORIGINS` para outra origem e reinicie a API. Uma chamada feita pelo navegador pode ser bloqueada mesmo quando a API responde por terminal. Restaure a configuração depois.
3. Altere localmente `DATA_PROVIDER` para `riot`. O startup deve falhar, pois esse modo ainda não foi implementado. Não interprete uma variável de configuração como uma funcionalidade existente.
4. Faça duas chamadas a `/health` e compare `X-Request-ID`. Cada resposta da aplicação usa um novo identificador para correlação de eventos.

Esses experimentos são propostos para você executar; um teste HTTP automatizado não comprova que os estados visuais foram revisados em um navegador.

## Alternativas e limitações

- Poderíamos gerar o cliente TypeScript a partir do OpenAPI. Com um único contrato, um pequeno validador é mais simples; com mais endpoints, a geração pode reduzir divergências.
- Poderíamos exigir Docker e uv desde o início. Eles não estão instalados, e não há persistência ainda. Usamos venv/pip e adiamos containers até haver necessidade.
- O health check confirma apenas que o processo responde. Não verifica Riot, banco ou Gemini. Um futuro endpoint de readiness terá responsabilidade diferente.
- CORS não autentica usuários e não impede chamadas feitas por outros programas. Autorização e limites de consumo precisarão de controles próprios.
- O snapshot Python fixa versões, mas não inclui hashes nem demonstra compatibilidade em sistemas operacionais não executados localmente.

## Erros comuns

- Exibir métricas ilustrativas sem dizer que são simuladas.
- Usar uma chave em `NEXT_PUBLIC_*`, que expõe seu valor ao navegador.
- Acreditar que uma anotação TypeScript valida automaticamente o JSON recebido.
- Concluir que todo o sistema está saudável porque `/health` retorna `ok`.
- Criar bancos, filas, agentes e abstrações que nenhum fluxo utiliza.
- Dizer que CI passou porque o arquivo do workflow existe.

## Perguntas de entrevista

- **Por que separar código determinístico de IA?** O cálculo de média, Top 4 e vitórias deve ser reproduzível e verificável. O LLM interpretará o resultado, sem substituir aritmética por geração de texto. As métricas ainda entram na Fase 1.
- **O que o health check prova?** Disponibilidade do processo e execução do contrato HTTP; não a saúde dos futuros provedores.
- **Por que validar novamente no frontend?** Porque uma resposta HTTP é entrada externa. Tipos de compilação não impedem um servidor de retornar outro JSON.
- **Que competência de IA esta fase já demonstra?** Preparação de contratos, limites, segurança e avaliação verificável; ainda não demonstra integração com modelos.
- **Como testar sem credenciais?** A fundação não chama serviços externos. Nas integrações futuras, substituiremos provedores por mocks e fixtures nas verificações principais.
