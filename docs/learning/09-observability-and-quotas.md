# Observabilidade: enxergar o que a IA realmente executou

## O problema e a solução

Uma resposta de chat pode exigir mais de uma chamada ao modelo e uma consulta de embeddings. Para entender consumo e falhas, precisamos registrar operações reais. A Fase 5 acrescenta o AI Lab, uma área **interna de desenvolvimento**. Ele ajuda quem mantém o software; o jogador continua usando histórico, métricas e Coach.

`modules/activity/repository.py` lê os registros já produzidos pelas fases anteriores. A tela `/lab` mostra modelo solicitado/retornado, versão do prompt, estado, falha segura, latência medida e tokens informados. Um resumo de turno registra quantas ferramentas/trechos/fontes participaram, sem enviar perguntas privadas para esse endpoint agregado. Abrir o Lab não faz inferência.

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
