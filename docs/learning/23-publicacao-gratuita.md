# Publicar uma demonstração sem depender de serviços pagos

## O que estamos publicando

A demonstração é uma cópia congelada e revisada: páginas Next.js, uma API FastAPI
de leitura, estatísticas materializadas e exemplos salvos. O código completo da
integração e do RAG continua no projeto; a demonstração não faz inferências novas.
Isso evita expor o banco pessoal e consumir a cota do Gemini durante visitas.

## Fluxo implementado

1. `package_portfolio.py` empacota três arquivos públicos e calcula o SHA-256.
2. O proprietário publica esse arquivo em uma Release versionada do GitHub.
3. `build_render_portfolio.py` instala dependências travadas e confere o pacote.
4. `demo/archive.py` valida tamanho, nomes permitidos, hashes e conteúdo antes de
   disponibilizar a pasta instalada. Nunca usa `extractall` em caminhos arbitrários.
5. `serve_render_portfolio.py` abre essa cópia em modo de leitura; não carrega
   `.env`, não coleta dados e não inicializa provedores.
6. `build_portfolio_web.mjs` fixa a URL pública da API no frontend. A interface
   espera o servidor acordar, com tempo limitado, cancelamento e tentativa manual.
7. `verify_portfolio_deployment.py` verifica as rotas públicas, CORS e os bloqueios
   por GETs. Isso complementa a revisão visual, não a substitui.

## Por que o arquivo pode ficar no disco efêmero

Um disco efêmero perde mudanças feitas enquanto o servidor está rodando. Aqui,
os arquivos são instalados durante o build e fazem parte do artefato publicado;
nenhuma visita modifica o conteúdo. Reiniciar usa essa mesma versão. Um aplicativo
que recebe conversas novas precisaria de persistência e outros controles: esta
solução de leitura não prova que gravações de usuários seriam duráveis.

## O que o checksum garante

O SHA-256 permite conferir se baixamos os mesmos bytes revisados. Ele não garante
que os dados sejam verdadeiros ou que o dono de um repositório seja confiável.
Por isso o checksum é fixado separadamente na configuração e o conteúdo também
passa pelos contratos. Mudar arquivo e manifesto do cache não pode ignorar o
checksum/manifesto da Release original.

## Limites e erros comuns

O plano gratuito pode dormir e tem cotas. Não prometemos disponibilidade constante.
A fase de espera só consulta prontidão: repetir automaticamente mensagens do Coach
seria outro comportamento e poderia consumir chamadas. Cancelar navegação deve
interromper a espera. Apontar um build público para uma API privada deve falhar.

Não coloque o banco de 269 MiB no histórico Git. Não confunda autenticação do VS Code
com a conta conectada em outra aplicação. Não use `push --force` para resolver um
destino incorreto. Publicar código não publica automaticamente a Release nem cria
os serviços de hospedagem.

## Testes e experimentos

`test_portfolio_archive.py` usa dados autorais para testar corrupção, arquivos
extras, caminhos `../`, credenciais em URLs e alteração do cache. Os testes de
`readiness.test.ts` simulam o servidor iniciando e a expiração do prazo; os testes
do portfólio bloqueiam consulta de jogadores quando recebem configuração privada.
Nenhum desses testes usa uma chave real.

Em uma cópia local, modifique o ZIP sem trocar o hash e tente instalá-lo. A operação
deve falhar antes de disponibilizar dados. Outro experimento é retornar HTML na
prontidão, seguido de JSON válido: a interface deve aguardar e continuar.

## Para entrevistas

- Por que um banco de leitura instalado no build funciona sem disco persistente?
- Qual a diferença entre arquivo, Release, commit, build e deploy?
- Como evitar que a API dormindo pareça uma falha imediata do produto?
- Por que um checksum não prova qualidade dos dados ou autorização?
- Quais testes foram executados localmente e quais dependem da hospedagem real?
