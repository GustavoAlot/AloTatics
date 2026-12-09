# Observabilidade: enxergar o que a IA realmente executou

## O problema e a solução

Uma resposta de chat pode exigir mais de uma chamada ao modelo e uma consulta de embeddings. Para entender consumo e falhas, precisamos registrar operações reais. A Fase 5 acrescenta o AI Lab, uma área **interna de desenvolvimento**. Ele ajuda quem mantém o software; o jogador continua usando histórico, métricas e Coach.

`modules/activity/repository.py` lê os registros já produzidos pelas fases anteriores. A API privada `/api/lab` fornece modelo solicitado/retornado, versão do prompt, estado, falha segura, latência medida e tokens informados; a antiga tela foi retirada da navegação do jogador. Um resumo de turno registra quantas ferramentas/trechos/fontes participaram, sem enviar perguntas privadas para esse endpoint agregado. Ler o Lab não faz inferência.

## Valores observados e ausentes

Tokens ausentes continuam nulos e aparecem como “—”. Latência é medida localmente e pode incluir validação/ferramenta, não apenas tempo de rede. Uma resposta salva ou idempotente mantém os metadados originais e não vira outra chamada no histórico. Não calculamos uma cobrança financeira nem apresentamos raciocínio privado como explicação.

## Duas cotas de geração, uma de embeddings

O orçamento global de geração já existia. Agora cada reserva pode incluir o hash de um UUID de sessão do navegador. O teto da sessão, por padrão 20 chamadas/24h, também vale para continuações do mesmo turno. O teto global permanece o valor configurado pelo responsável; no ambiente do proprietário era 100. Embeddings continuam com um orçamento global separado, por padrão 20.

```python
# Cada chamada, não cada mensagem, reserva uma tentativa.
await run_in_threadpool(
    self.analyses.reserve, player_id, execution, self.settings,
    continuation=index > 0, session_hash=session_hash,
)
```

A sessão é anônima e pode ser trocada: **não é autenticação nem uma proteção suficiente para um serviço público pago**. O orçamento global, cooldown do provedor, lock e rotas locais continuam essenciais. Persistência conserva as reservas após reiniciar. Falhas contam de forma conservadora; cache não cria reserva.

O Lab calcula quando reservas antigas sairão da janela móvel, considerando também cooldown/intervalo. Os contadores locais não revelam a cota restante no Google e não podem aumentá-la.

## Arquivos e testes

`modules/activity/schemas.py`, `modules/activity/repository.py`, `modules/activity/router.py`, migração 0005 e `features/activity/lab-view.tsx` implementam a leitura. `core/requests.py` gera o hash da sessão e limita corpos de requisição. `test_phase5.py` verifica filtros, privacidade, dados ausentes, cotas/reinício e horários de liberação. Nenhuma chave é exigida.

Experimente consultar o Lab antes/depois de ler um relatório salvo; repetir o mesmo UUID de envio; provocar falha com o provedor simulado; usar uma sessão diferente e verificar que o contador global continua. Não apague reservas para fazer uma demonstração parecer mais barata.

## Alternativas e limites

Não adicionamos Langfuse ou uma infraestrutura de telemetria distribuída: o banco e os traces atuais atendem à execução local. Vários workers exigiriam coordenação e testes de concorrência que ainda não estão implementados. Perguntas/segredos não devem ser incluídos em logs para facilitar depuração.

## Para entrevistas

- Por que chamadas, mensagens e tokens são grandezas diferentes?
- Como demonstrar que um cache hit não consumiu outra inferência?
- Por que um UUID anônimo não substitui login/autorização?
- O que a latência medida inclui e o que fica ausente?
## Experimento controlado de indisponibilidade — 07/12/2026

Isolar uma falha é comparar pedidos conhecidos, alterando uma dimensão por vez, registrando também os fracassos. HTTP 503 recebido do Google identifica a origem da resposta; sozinho não determina se um tipo de pedido aumenta a chance da falha. Cota local, cota do provedor, tamanho do contexto e teto de saída são controles diferentes.

O caminho real é `api/provider_check.py` → `modules/activity/provider_check.py` → porta `ConnectivityProvider` → `infrastructure/gemini.py`. O teste usa texto próprio ou demo fixa, reserva o consumo antes da chamada e salva hashes, latência e uso fornecido. Só aceita casos nomeados; não permite enviar um prompt, modelo ou URL arbitrário. A API de saúde e a leitura do Lab não gastam chamadas. Categorias finitas de erro ajudam a investigar sem salvar mensagens que possam carregar conteúdo privado.

Um pedido de 30 caracteres recebeu 503; um contexto de 8.424 caracteres funcionou. Duas saídas com referências de schema expandidas funcionaram, mas o schema original também funcionou depois. Portanto, remover referências ou reduzir tokens não foi adotado como uma cura sem comprovação. A última análise normal, com recuperação de documentos, ainda falhou. Reinícios de desenvolvimento, tempo e diferenças entre o teste sem RAG e a rota normal limitam a comparação. Treze casos não medem a disponibilidade geral do modelo.

O proprietário autorizou dez reservas extras, elevando temporariamente a sessão de 20 para 30, com global 100. A configuração voltou a 20 e as reservas não foram apagadas. Uma alternativa seria um script chamando o SDK diretamente, mas ele precisaria compartilhar contabilização e cancelamento; usar outra sessão para contornar a cota invalidaria o controle.

`test_provider_check.py` verifica isolamento, parâmetros fixos, quotas, cooldown e origem. `test_gemini_sdk.py` verifica o HTTP real do SDK com transporte simulado, uma tentativa e ausência de segredos nos logs. Esses testes não reproduzem capacidade do Google. Um experimento futuro autorizado deve repetir pares em horários distintos ou comparar modelos mantendo os demais fatores, sem ativar cobrança ou reenviar conversas pessoais.

Perguntas de entrevista: por que o primeiro sucesso não prova a causa? Como preservar o orçamento sob cancelamento? Por que 503 não significa automaticamente cota esgotada? Que dados faltam para concluir que o schema causou o problema? Veja [resultados reais](../verification/gemini-controlled-checks.md).
