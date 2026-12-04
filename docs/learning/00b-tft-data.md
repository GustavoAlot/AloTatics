# Fase 1 — Dados confiáveis antes de chamar um LLM

## 1. O conceito e o problema

Um treinador de IA só pode se fundamentar em dados que realmente existem. Esta etapa constrói a fronteira entre fontes externas, contratos normalizados, persistência e cálculo determinístico. Ainda não há LLM: estamos preparando evidências que o modelo poderá interpretar depois.

O problema concreto é evitar conclusões falsas causadas por dados misturados, métricas erradas ou indisponibilidade de um provedor. Por exemplo: uma média que mistura Double Up e TFT ranqueado não significa a mesma coisa que uma média de uma única fila.

## 2. Como funciona

1. Uma requisição identifica explicitamente a fonte: `demo` ou `riot`.
2. Um provedor resolve o perfil e retorna IDs de partidas recentes.
3. O serviço verifica quais snapshots já foram salvos e busca apenas os novos.
4. Pydantic valida a resposta externa e seleciona o participante solicitado.
5. Uma transação salva o lote completo com uma chave única de jogador + partida.
6. Python filtra fila, set, patch e amostra; calcula as métricas exatamente.
7. Zod valida o retorno antes de o frontend utilizá-lo.

O contrato compartilhado é um `Protocol` Python, em `apps/api/app/modules/players/ports.py`:

```python
class MatchDataProvider(Protocol):
    async def get_player(self, game_name: str, tag_line: str, region: str) -> ResolvedPlayer: ...
    async def get_matches(self, puuid: str, limit: int) -> list[str]: ...
    async def get_match_details(self, match_id: str, puuid: str) -> Match: ...
```

O serviço não precisa conhecer a autenticação da Riot ou o formato do arquivo de fixtures. Essa separação também nos permitirá testar ferramentas de agentes com uma fonte previsível, sem consumir cota externa.

## 3. Onde está implementado

| Responsabilidade | Arquivos |
| --- | --- |
| Contratos e observações normalizadas | `modules/players/schemas.py`, `modules/players/providers/normalize.py` |
| Dados oficiais e resiliência | `modules/players/providers/riot.py` |
| Cenários fictícios estáveis | `modules/players/providers/demo.py`, `data/fixtures/demo.json` |
| Cache e sincronização incremental | `modules/players/service.py` |
| ORM, transações e migração | `modules/*/repository.py`, `modules/*/models.py`, `infrastructure/database.py`, `apps/api/migrations/` |
| Estatística reproduzível | `modules/analytics/service.py` |
| Fronteira TypeScript em execução | `apps/web/src/features/players/contracts.ts`, `features/players/api.ts` |

Os caminhos Python acima são relativos a `apps/api/app`.

## 4. O que o backend calcula

O cálculo de Top 4 usado em `calculate_metrics` é:

```python
top_four_rate = round(100 * sum(m.placement <= 4 for m in matches) / count, 2) if count else None
```

Para colocações `[1, 4, 5, 8]`, a média é `4,5`, Top 4 é `50%` e vitórias são `25%`. O teste em `test_performance.py` verifica esse exemplo. Um LLM não precisa nem deve calcular essa aritmética.

Uma amostra vazia tem taxa/média `null`. Zero seria uma afirmação diferente: “a amostra existe e ninguém atingiu o resultado”. A interface apresenta ausência de dados de forma explícita.

## 5. Como testar

Na raiz, com a virtualenv instalada:

```powershell
.\.venv\Scripts\python.exe -m pytest apps/api
.\.venv\Scripts\python.exe -m pytest apps/api/tests/test_riot.py
.\.venv\Scripts\python.exe -m pytest apps/api/tests/test_performance.py
```

Os testes principais usam `httpx2.MockTransport`, fixtures e banco isolado. Cobrem falhas 401/403/404/429/5xx, timeout, cooldown, contratos inválidos, cache, deduplicação e preservação dos dados quando um lote falha. A validação real é um comando separado em `scripts/verify_riot.py` e usa a chave apenas do `.env` local.

O teste PostgreSQL real exige `TEST_DATABASE_URL` de um banco de teste. Sem ele, o skip é proposital e deve ser informado; compilação de DDL e SQLite não comprovam execução PostgreSQL.

## 6. Experimentos práticos

1. Carregue Caio com 20 partidas, selecione 50 e observe que o filtro não importa dados novos. Pressione Sincronizar e compare as contagens.
2. Sincronize a mesma janela imediatamente. A resposta deve indicar cache e não buscar detalhes novamente. Aumentar a janela pode exigir novas consultas.
3. Filtre o demo por fila normal. Como o cenário foi preparado com ranqueadas, a amostra fica vazia; não preenchemos números para manter o dashboard bonito.
4. Compare as duas janelas com 20 e 50 selecionadas. Com apenas 50 partidas salvas, não existem 50 anteriores para comparar. Observe os tamanhos explícitos.
5. Leia o teste de 429 e altere `Retry-After`. Verifique que uma segunda chamada não atinge o transporte durante o cooldown.
6. No teste de persistência, faça o segundo detalhe falhar. Verifique que um lote parcial não aparece como sincronização concluída.

Não é necessário gastar cota real para esses experimentos.

## 7. Alternativas consideradas

- Exigir PostgreSQL imediatamente: mantém um único banco, mas bloquearia a execução local sem Docker/servidor. Usamos uma alternativa local portátil e deixamos a diferença de verificação explícita.
- Salvar todo o JSON da Riot: parece mais rápido, mas preserva dados de outros participantes sem necessidade e espalha o contrato externo pela aplicação.
- Usar um framework de agentes agora: não resolve dados incorretos ou métricas mal definidas. A integração direta e testável vem primeiro.
- Classificar composições completas: exigiria uma regra de domínio mais complexa. O agrupamento atual por trait dominante é simples, transparente e limitado.

## 8. Limitações

Tabuleiro final não contém sequência de compras, gastos por rodada, rerolls ou motivos de uma derrota. Correlações entre nível final e colocação não comprovam que decisões de economia causaram o resultado.

Ranking é o snapshot da sincronização, e não o elo de cada partida antiga. O patch vem do prefixo de `game_version`; hotfixes não são identificados independentemente. A lista recente pode conter modos que ficam fora das métricas escolhidas. Comparações podem ter patches e tamanhos de amostra diferentes.

Locks e limites em memória são adequados ao processo local atual. Vários workers ou uma demo pública exigirão coordenação e autorização adicionais. Nenhuma proteção de prompt injection foi implementada nesta fase porque ainda não há entrada para um modelo; ela será um controle próprio, além dos contratos de dados.

## 9. Erros comuns

- Tratar 403 como prova inequívoca de chave expirada: também pode ser falta de permissão.
- Confundir `americas` com `BR1` ou chamar ranking no host regional.
- Usar `queueId` depreciado sem aceitar `queue_id` canônico.
- Atribuir custo à raridade da unidade, que é outro campo/conceito.
- Misturar demo e real quando a API falha.
- Comparar duas médias sem mostrar as quantidades de partidas.
- Chamar um agrupamento por trait de classificação completa de composição.

## 10. Perguntas de entrevista

- **Por que mocks de provedor são importantes para IA?** Eles permitem testar o caminho que futuramente fornecerá evidências ao agente sem depender de rede, credenciais ou cota.
- **Por que não deixar o LLM calcular a taxa de Top 4?** A regra é exata; código determinístico oferece um resultado auditável e um denominador explícito.
- **O que impede duplicatas?** IDs estáveis, leitura dos snapshots existentes, deduplicação de IDs recebidos e uma chave primária composta no banco.
- **Como lidar com indisponibilidade?** Erros seguros, tentativas limitadas, cooldown, cache e leitura dos dados já persistidos; não trocar a fonte silenciosamente.
- **Qual a diferença entre observar e inferir?** Observamos colocação, nível e unidades finais; causas das decisões intermediárias não estão no contrato disponível.
- **Como isso se conecta ao próximo LLM?** O diagnóstico receberá métricas calculadas e evidências selecionadas, depois terá seu formato validado. Validação estrutural não comprova veracidade factual.
