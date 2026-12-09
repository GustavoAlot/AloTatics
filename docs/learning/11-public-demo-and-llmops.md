# Preparar uma demonstração sem expor o ambiente pessoal

## Objetivo

O ambiente local tem chaves, partidas reais e conversas do proprietário. Publicar essa mesma configuração seria uma mudança de escopo. A Fase 5 prepara um candidato de demonstração com banco separado, dados fictícios e exemplo de IA gravado. Publicação continua exigindo revisão/aprovação e resolução dos gates externos.

O chat local continua interativo. No modo público implementado, a pergunta e a resposta são fixas, com aviso de gravação e fontes da geração original. Isso demonstra o produto sem oferecer um endpoint público de inferência. Não é um novo cache hit nem uma resposta produzida naquele momento.

## Fluxo real

1. `prepare_public_demo.py` cria um arquivo novo, migra e grava somente os dois perfis autorais. Nunca copia/reseta o banco pessoal.
2. `serve_public_demo.py` fornece configuração explícita sem dotenv, com credenciais vazias e flags de provedores desativadas.
3. `assert_public_database` recusa perfis reais ou atividades privadas. A API serve leituras e lookup fixo da demo; bloqueia Lab, conversas, geração e embeddings.
4. A interface recebe `mode=public_demo`, mostra o aviso de demonstração, o exemplo gravado e textos de apoio sem ferramentas internas.
5. `package_demo.py` empacota uma allowlist de fontes/configurações com hashes e gates pendentes; não faz push/deploy.

```powershell
.\.venv\Scripts\python.exe scripts/serve_public_demo.py --database .artifacts/public-review.db --port 8001
.\.venv\Scripts\python.exe scripts/check_public_demo.py
```

O módulo da aplicação agora exporta uma factory, sem criar configuração no import. Isso evita que um comando de demonstração carregue acidentalmente o `.env` pessoal antes de receber a configuração segura. O launcher local usa `--factory`; o caminho antigo mantém um alias de factory.

## Hosting e política

### Atualização: dados reais em uma cópia pública revisada

O pedido de portfólio de 09/12/2026 acrescentou outra factory, sem enfraquecer as
regras da demo fictícia. Um **snapshot público** é uma cópia congelada e selecionada
dos dados que queremos demonstrar. Ele permite navegar sem depender de chaves,
disponibilidade do modelo ou do banco pessoal.

O fluxo é: coleta privada explícita → estatísticas materializadas → seleção do
perfil/conversas → projeção de campos permitidos → artefato revisado → API de
leitura. `demo/portfolio_export.py` copia somente as informações de exibição e duas
tabelas de agregados; `demo/portfolio_app.py` reutiliza os cálculos de dashboard e
as consultas estatísticas. O arquivo público não contém PUUIDs, sementes de coleta,
execuções, prompts internos ou o histórico completo de conversas. As respostas
publicadas preservam o texto/data; omitir erros do exemplo não os apaga da auditoria.

O manifesto tem hashes para detectar mudança dos arquivos e só é escrito ao final.
Isso não é uma assinatura: quem consegue substituir o arquivo e o manifesto pode
recalcular hashes. A API também verifica contratos, tabelas permitidas e o snapshot
selecionado. A revisão do texto continua necessária; contrato válido não prova
qualidade da resposta.

Um detalhe importante é o WAL do SQLite: a conexão de exportação usa `mode=ro`,
para enxergar gravações já confirmadas do banco ativo. Só o arquivo público fechado
usa `immutable=1`. Usar immutable no banco em uso pode ignorar dados recentes do
WAL. O teste grava um valor confirmado antes de ler pelo exportador e exige vê-lo.

Exemplos reais de testes: `test_portfolio.py` comprova omissão de falhas na cópia,
preservação dos originais, impossibilidade de escrever na referência pública,
rejeição de alterações e ausência de rotas privadas. `portfolio.test.tsx` comprova
a seleção do perfil sem sincronizar, troca dos exemplos, data do relatório e
filtros estatísticos. A prévia é iniciada com `scripts/preview_portfolio.py` e os
resultados efetivos estão na [verificação](../verification/portfolio-preview-20261209.md).

Experimento: modifique um texto no artefato local e tente iniciar a prévia; o hash
deve impedir a carga. Faça isso em outra cópia, preservando o candidato revisado.
Para entrevistas: por que exportar uma allowlist em vez de copiar todo o banco?
Por que omitir falhas não autoriza apresentar um relatório antigo como novo?
Quando uma referência congelada é suficiente e quando precisamos de atualização?

`docs/deployment/public-demo.md` registra fontes oficiais verificadas, limitações dos planos e gates. `render.yaml` é apenas um blueprint para revisão. Não foram criadas contas, registrados produtos ou habilitados pagamentos. Banco fictício de leitura pode ser regenerado em armazenamento efêmero; dados pessoais e contadores de consumo não poderiam depender dessa mesma estratégia.

Não colocamos chaves em `NEXT_PUBLIC_*`. A URL pública da API é definida antes do build web e o CORS usa a origem exata. A versão pública foi testada pela API local, mas o navegador/hosting real ainda exigem verificação própria. A revisão documental das políticas não equivale a aprovação da Riot ou certificação jurídica.

## Alternativas, limites e entrevistas

Um chat público ao vivo exigiria identidade/autorização, proteção de consumo coordenada, decisões de privacidade/público e aprovação. Não adicionamos um login fictício para alegar segurança. Exemplos gravados são úteis quando rotulados e rastreáveis à execução real; respostas inventadas com aparência de geração seriam enganosas.

Experimente iniciar produção com uma chave ou flag de geração ativa; usar o banco pessoal; acessar `/api/lab` diretamente; trocar o nome do perfil em um lookup público. As barreiras devem valer no servidor, independentemente da navegação.

Explique: por que separar banco/configuração; como um build inclui variáveis públicas; quais dados estão no artefato; quais gates foram realmente testados; o que precisa acontecer antes de publicar e antes de liberar IA pública ao vivo.
