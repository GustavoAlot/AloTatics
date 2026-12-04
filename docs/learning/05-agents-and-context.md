# Agente limitado e memória de conversa

## O que mudou

O diagnóstico da Fase 2 tem um caminho fixo com uma inferência. O Coach da Fase 3 deixa o modelo escolher consultas e usar os resultados para decidir o próximo passo. Esse ciclo já demonstra um agente pequeno, com escopo de leitura e parada imposta pelo backend. Não controla o TFT, não tem objetivos em segundo plano nem usa vários agentes.

Memória, aqui, significa selecionar parte da conversa salva para a próxima inferência. O modelo não aprende novos pesos nem retém sozinho a sessão. Guardar uma conversa no banco não significa enviar tudo ao modelo.

## Como o projeto controla contexto e execução

`modules/coach/service.py` seleciona até quatro turnos anteriores bem-sucedidos e envia suas perguntas/respostas como memória não confiável. Falhas ficam no histórico visível, mas são excluídas do contexto. Se o limite de caracteres apertar, os turnos mais antigos saem primeiro. A pergunta atual nunca é truncada silenciosamente; cada resposta registra quantos turnos entraram e saíram.

Cada turno usa um dashboard consistente. As ferramentas recebem esse objeto, sem decidir perfil ou filtros. Os filtros são fixados na conversa; o set efetivo fica registrado quando há dados. Sincronizar partidas pode alterar consultas futuras, mas não reescreve resultados de turnos antigos. O prompt manda consultar ferramentas novamente para números pessoais, em vez de confiar em números antigos da memória.

O contexto contado inclui instrução, declarações e conteúdos serializados. O limite de 24.000 caracteres é um controle de tamanho, não uma previsão de tokens. Assinaturas nativas também participam da serialização durante o ciclo.

## Parada, quotas e falhas

Por padrão, cada envio admite três inferências e quatro consultas, com 2.048 tokens de saída por inferência. Na última etapa só `finish_coaching` é permitida. O backend rejeita consultas extras mesmo que o provedor ignore essa configuração. Há timeout por inferência, por turno e por espera de ferramenta. As consultas são pequenas e somente de leitura; cancelar a espera não mata uma thread Python já em execução.

Todas as inferências reservam uma chamada no mesmo orçamento persistido de Insights. Continuações do mesmo turno pulam apenas o intervalo entre interações; não pulam orçamento nem cooldown do provedor. Um erro também conta conservadoramente. Não há retry invisível ou promessa de custo financeiro igual a zero: o app não consegue verificar o plano da chave.

`modules/coach/repository.py` salva os turnos em SQLite/PostgreSQL. Um UUID identifica um envio: repetir o mesmo UUID/texto recupera o resultado; trocar o texto com o mesmo UUID gera conflito. Se a conexão falha, o frontend mantém esse identificador para verificar o envio. Reiniciar o servidor transforma turnos interrompidos em falhas registradas, sem inferir novamente. Esse é um fluxo local de um worker, sem coordenação distribuída.

## Privacidade

Os dados automáticos de ferramentas omitem identidade, PUUID, IDs de partida, ranking e timestamps. Texto livre é diferente: perguntas e parte das respostas anteriores vão ao Google como o usuário/modelo as escreveu. A interface informa isso antes do envio. Todas as rotas de conversa, inclusive leituras de demo, exigem cliente/Host local e origem permitida.

## Testes, alternativas e limitações

`tests/test_coach.py` cobre poda de memória, persistência após reiniciar a aplicação, limites, cooldown compartilhado, timeouts e idempotência. `scripts/eval_coach.py` usa dez cenários reproduzíveis e não faz chamadas externas. Uma conversa real de demo validou o ciclo; isso não é um benchmark de qualidade do modelo.

Poderíamos resumir conversas longas com outro LLM, mas isso adicionaria consumo e risco de apagar detalhes. Para o MVP, recência limitada é mais simples e explícita. Busca semântica de memória, LangGraph e retomada durável por etapa só entram se uma necessidade concreta justificar.

Experimentos: reduza `COACH_MAX_HISTORY_TURNS`, compare os contadores da resposta; peça dados de outra fila numa conversa já vinculada e confirme que as ferramentas não mudam de escopo; force mais consultas e observe a parada; reinicie após simular um turno interrompido.

## Para explicar numa entrevista

- Por que persistência não é a mesma coisa que janela de contexto?
- Quais limites são impostos pelo backend e quais são instruções que o modelo ainda pode descumprir?
- Como uma chave idempotente ajuda após timeout de rede?
- Quando LangGraph agregaria valor a este ciclo?
- O que os dez replays demonstram e o que exigiria avaliação de modelos reais?
