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

`docs/deployment/public-demo.md` registra fontes oficiais verificadas, limitações dos planos e gates. `render.yaml` é apenas um blueprint para revisão. Não foram criadas contas, registrados produtos ou habilitados pagamentos. Banco fictício de leitura pode ser regenerado em armazenamento efêmero; dados pessoais e contadores de consumo não poderiam depender dessa mesma estratégia.

Não colocamos chaves em `NEXT_PUBLIC_*`. A URL pública da API é definida antes do build web e o CORS usa a origem exata. A versão pública foi testada pela API local, mas o navegador/hosting real ainda exigem verificação própria. A revisão documental das políticas não equivale a aprovação da Riot ou certificação jurídica.

## Alternativas, limites e entrevistas

Um chat público ao vivo exigiria identidade/autorização, proteção de consumo coordenada, decisões de privacidade/público e aprovação. Não adicionamos um login fictício para alegar segurança. Exemplos gravados são úteis quando rotulados e rastreáveis à execução real; respostas inventadas com aparência de geração seriam enganosas.

Experimente iniciar produção com uma chave ou flag de geração ativa; usar o banco pessoal; acessar `/api/lab` diretamente; trocar o nome do perfil em um lookup público. As barreiras devem valer no servidor, independentemente da navegação.

Explique: por que separar banco/configuração; como um build inclui variáveis públicas; quais dados estão no artefato; quais gates foram realmente testados; o que precisa acontecer antes de publicar e antes de liberar IA pública ao vivo.
