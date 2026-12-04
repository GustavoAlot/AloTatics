# Avaliações e guardrails com evidências verificáveis

## Conceitos

Uma avaliação executa casos definidos e compara resultados com critérios explícitos. Um guardrail limita o que a aplicação aceita ou executa. No AloTactics, validação de argumentos, escopo, quotas, limites de contexto e referências são controles de backend; instruções ao modelo complementam esses controles, mas não os substituem.

## O que executamos na Fase 5

`scripts/evaluate_all.py` reúne três suítes:

- **10 replays do Coach:** chamadas nativas predeterminadas contra ferramentas e dados reais do backend.
- **8 casos de recuperação:** vetores reais gravados de textos autorais/públicos e perguntas fixas, com ranking/filtros atuais.
- **12 casos de guardrails:** SQL/ferramenta desconhecida, troca de escopo, evidência/fonte/URL inventada, ciclo excessivo, pedido de jogo ao vivo, entrada/corpo grande, origem/Host inválidos e cota de sessão.

```powershell
.\.venv\Scripts\python.exe scripts/evaluate_all.py --save --output .artifacts/quality-latest.json
```

Os casos rodam em bancos isolados e usam provedores controlados ou vetores gravados. O comando não chama Gemini ou Riot. `--save` grava só os resultados realmente obtidos no banco local do Lab; não instala um selo fixo de aprovação. A migração 0005 guarda horário, suíte, modo, casos e contagens, inclusive falhas. O endpoint do Lab é somente leitura e não dispara testes.

## O que “30 casos passaram” significa

Significa que aqueles contratos e regressões passaram nesta execução. Não significa 100% de respostas corretas, imunidade a jailbreak, boa recuperação para qualquer pergunta ou robustez sob carga. O modelo dos replays é controlado; os testes não medem sua escolha real de ferramenta. A base de recuperação tem somente cinco documentos. As limitações de cada suíte ficam junto aos resultados.

Testes de unidade/integrados continuam separados: `test_phase5.py` testa cotas persistidas, Lab, produção sem chaves/dados privados e corpos grandes. A suíte total também inclui falhas de transporte, vetores inválidos, fonte/patch incorretos e uma passagem hostil que não amplia a allowlist. PostgreSQL e navegador permanecem gates distintos quando indisponíveis.

## Guardrails novos

`RequestSizeMiddleware` recebe até 32 KiB por padrão antes de interpretar uma requisição mutável. O prazo de 10 segundos limita **o recebimento do corpo**, sem cancelar gerações legítimas após dez segundos. A resposta segura não ecoa o corpo e continua dentro do CORS configurado.

O modo público recusa chaves/flags de provedores, exige banco isolado e impede endpoints internos mesmo com acesso direto. A tela escondida é apenas apresentação: o backend é a barreira. Sessões anônimas limitam o uso local, mas não são autorização para reabrir geração pública.

## Experimentos e erros comuns

- Force um caso a falhar e observe a falha persistida no Lab.
- Troque uma fonte por um ID inventado e confirme a rejeição antes de apresentar a resposta.
- Envie um corpo em partes acima do limite; a API deve responder 413 sem chamar um modelo.
- Reabra o navegador com outra sessão e confira que o contador global não desaparece.
- Não altere expectativas/fixtures só para manter uma contagem verde. Mudanças de corpus exigem recaptura explícita e revisão.

Avaliação por outro LLM, datasets maiores, calibração semântica e red teaming mais amplo são próximos incrementos de qualidade, não capacidades entregues por esses replays.

## Perguntas de entrevista

- Como separar falha de recuperação de interpretação incorreta?
- Que tipo de confiança um teste de transporte fornece?
- Por que prompts e filtros determinísticos cumprem papéis diferentes?
- Como registrar resultados sem inventar métricas de qualidade?
