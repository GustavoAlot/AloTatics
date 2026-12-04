# 12 — Integridade, transações e auditoria na prática

## O que estamos garantindo

Integridade é impedir estados inválidos no banco, mesmo quando uma requisição falha. Atomicidade faz um conjunto de alterações ser confirmado inteiro ou desfeito inteiro. Rastreabilidade liga um resultado aos dados e ao código usados para produzi-lo. Backup só oferece evidência de recuperação depois de uma restauração testada.

Esses conceitos apareceram na revisão real de 04/12/2026: o banco estava consistente, mas SQLite aceitava órfãos; um diagnóstico podia registrar sucesso antes de salvar o relatório; um cancelamento deixava uma reserva como `running`. Testes felizes não verificavam essas garantias.

## Fluxo implementado

1. Uma única API assume o banco com `core/runtime.py` antes de migrar ou recuperar trabalho interrompido. Outra API usando o mesmo banco é recusada.
2. `infrastructure/database.py` habilita `PRAGMA foreign_keys=ON` em cada conexão SQLite. A migração `0006` acrescenta a ligação única entre relatório e execução, além dos campos privados de proveniência.
3. `modules/diagnostics/service.py` reserva uma tentativa antes de chamar o provedor. Essa reserva precisa sobreviver mesmo se a geração falhar; perder a reserva esconderia consumo possível.
4. Após validação, `modules/diagnostics/repository.py` salva relatório e sucesso da execução na mesma transação. Se a publicação falhar, o relatório anterior continua válido, a tentativa permanece contada e a geração não é repetida.
5. Cancelamentos durante reserva/publicação deixam essas operações terminarem com estado consistente. Uma interrupção durante o provedor vira falha segura. No próximo startup, reservas abandonadas são reconciliadas sem reenviar conteúdo ou devolver quota automaticamente.

Uma transação SQL não inclui a requisição ao Gemini. Não existe rollback da chamada externa: ela pode ter consumido quota mesmo que o processo caia antes de receber a resposta. Por isso usamos estados persistidos e contagem conservadora, em vez de prometer execução exatamente uma vez no provedor.

## De onde veio um relatório

`core/provenance.py` calcula hashes canônicos e um identificador do código/locks. O manifesto privado registra as partidas exatas das janelas atual/anterior e hashes do contexto, instrução e schema. O mesmo conjunto filtrado alimenta as métricas e a linhagem. O Coach usa um único snapshot por turno.

`modules/activity/audit.py` resolve essas referências, confere hashes e recalcula métricas do relatório. Novas partidas importadas não mudam a entrada histórica registrada. `scripts/verify_audit.py --execution-id UUID` faz essa conferência sem IA e sem imprimir identidade. Dados antigos sem manifesto retornam `legacy_without_manifest`: inventar a origem anterior seria pior do que admitir a lacuna.

Um hash detecta diferença em relação ao valor guardado. Não prova autenticidade se alguém pode editar banco e hash juntos. Também não prova que uma recomendação em português é verdadeira. Mantemos separados contrato, integridade, origem e qualidade semântica.

## Logs e restauração

`core/observability.py` associa UUID da requisição às execuções de IA e registra eventos JSON em UTC. Logs locais rodam com limite de tamanho/arquivos; não incluem pergunta, nome do jogador, chave ou raciocínio privado. Tokens só são os fornecidos pelo provedor. Em hosting, stdout exige retenção configurada; arquivo em disco efêmero não é durabilidade.

`scripts/backup_db.py` usa a API de backup online do SQLite, verifica integridade/referências e gera manifesto com checksum, revisão e contagens. `restore` só aceita destino novo. Fizemos a restauração real em outro arquivo e a verificamos. Isso não substitui cópia independente do disco nem comprova restauração PostgreSQL.

Comandos completos e cuidados operacionais estão no [runbook](../deployment/operations.md); resultados reais estão na [verificação](../verification/hardening.md).

## Testes que sustentam as decisões

`apps/api/tests/test_hardening.py` tenta inserir órfão, injeta falha ao gravar relatório, cancela em três momentos do fluxo, simula reserva abandonada, confere manifesto após nova importação, altera um snapshot e exige detecção. Também testa correlação/redação, rotação, lock entre processos, backup/restore e readiness com schema incorreto.

`apps/web/tests/player-controls.test.tsx` verifica comportamentos reais de seleção/busca/teclado em jsdom. `presentation.test.ts` preserva os dados canônicos e testa a limpeza de rótulos só na exibição. São regressões de componentes; não são um navegador real nem uma avaliação visual.

## Alternativas, limites e erros comuns

- Habilitar FK só na criação do banco falha: a opção pertence à conexão. Por isso usamos o evento de conexão do engine.
- Dois commits seguidos não são uma transação única. A falha entre eles era precisamente o defeito reproduzido.
- Repetir a chamada de IA para consertar erro de SQL pode gastar outra quota e produzir outra resposta. Corrigimos persistência/estado sem nova inferência automática.
- Um lock `asyncio` protege só um processo. O lock de banco/arquivo rejeita outra instância; ainda não oferecemos múltiplos workers, quotas distribuídas ou failover.
- Restaurar por cima do arquivo aberto arrisca dados. A ferramenta exige outro caminho e o operador revisa antes de trocar a configuração.
- Todo registro antigo não ganha automaticamente proveniência nova. Valores históricos desconhecidos permanecem nulos.

Uma fila durável, múltiplos workers e coordenação distribuída podem fazer sentido com carga/necessidade reais, mas acrescentariam complexidade sem resolver por si só idempotência do provedor. Não adotamos microsserviços ou um framework de agentes para corrigir transações locais.

## Experimentos e entrevista

Em um banco temporário, execute os testes negativos, compare o estado antes/depois e explique por que o relatório anterior continua legível. Restaure um backup em caminho novo e compare revisão/contagens. Altere um snapshot de teste e observe `snapshot_mismatch`; nunca faça esse experimento no banco pessoal.

Perguntas úteis: por que a reserva é um commit separado? O que acontece se o processo cai depois que o provedor cobrou? Como distinguir um evento de log ausente de uma reserva inexistente? O que o hash comprova e o que não comprova? Por que o projeto rejeita dois workers hoje? Qual teste reproduz o bug que cada correção resolve?
