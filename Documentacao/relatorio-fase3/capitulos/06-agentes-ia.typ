#import "../componentes.typ": *

= Implementação assistida por agentes de IA

== Ferramentas e configuração

Foi usado o *Claude Code* com o modelo *Claude Opus 5.6*, em sessões na linha de comandos a 30 e 31 de dezembro de 2026. *O agente escreveu praticamente todo o código, os testes e a documentação, bem como a primeira versão deste relatório*, a partir das minhas instruções e decisões. Os commits não têm linha de coautoria por opção minha; a utilização de IA é declarada aqui.

A configuração do agente foi feita por instruções, sem _skills_ específicas do projeto:
- `AGENTS.md`, já existente na base e atualizado em cada funcionalidade: arquitetura, regras do pipeline, convenções e armadilhas conhecidas;
- `PROGRESS.md`: estado, próximos passos, falhas conhecidas e medições, para passar o trabalho entre sessões;
- memória local do agente, com regras de trabalho: partir do commit oficial, não tocar nas branches da Fase 2, fazer commits pequenos e desligar a VM depois de cada uso.

== Tarefas, decisões e validação

#tab-junta([Tarefas apoiadas, decisões do autor e evidência], tabela(colunas: (1.2fr, 2fr, 2.2fr, 1fr),
  [Tarefa], [Papel do autor], [Validação], [Commits],
  [Ponto de partida], [Notei que o agente estava a trabalhar sobre a Fase 2 do grupo e pedi para voltar ao repositório oficial.], [Branch nova a partir de `0523102`.], [—],
  [Escolha das funcionalidades], [Aprovei as três, a partir de uma análise dos relatórios da Fase 1 e de uma recomendação do agente.], [Comparação das especificações de origem, feita pelo agente.], [—],
  [Filas de vídeo], [Propus dividir o worker, questionei se era a melhor estratégia, pedi alternativas e a análise de Kubernetes com GPU, e aprovei as três filas depois de explicadas.], [Medição na VM, com e sem transcrição a decorrer.], [`0146dc8`],
  [Silêncios], [Aprovei a funcionalidade e experimentei-a.], [Testes automáticos; teste manual com um vídeo real (secção 7.2).], [`1f2afbe` `5efd6cb`],
  [Robustez e quota], [Aprovei a lista de falhas a corrigir e a ordem.], [Testes automáticos e falhas provocadas na VM.], [`0169f5c` `db9e3b3` `feed9fb`],
  [Anonimização], [Pedi que se tentassem as matrículas antes de recorrer ao plano de ficar só pelos rostos.], [Comparação de três modelos; testes; testes manuais com três vídeos reais (secção 7.2).], [`7af2136` `a0d5b46` `739b094`],
  [Correções após uso], [Usei a aplicação com ficheiros reais: reparei no envio lento, e um `trim` meu foi recusado.], [Teste de regressão para o `trim`.], [`1ffdae1` `7c87d77`],
  [Reenquadramento], [Aprovei os formatos, o movimento suave e o corte ao centro sem rostos.], [Testes automáticos, ponta a ponta e inspeção visual de um vídeo sintético; testes manuais com quatro vídeos (secção 7.2).], [`062ee2a` `2d813b0` `f16f6b0` `2256764`],
))

O Anexo B contém os pedidos mais relevantes.

*Como validei.* Validei pelo comportamento da aplicação, e não com uma revisão do código linha a linha: discuti e aprovei as propostas principais antes de serem implementadas, e experimentei as três funcionalidades no browser, com vídeos descarregados da Internet (secção 7.2). A correção do código assenta nos testes automáticos, escritos e corridos pelo agente (capítulo 7).

== Análise crítica

*Onde ajudou.* A leitura e os testes do código de base revelaram falhas que não estavam no enunciado: cancelar não parava o worker, os vídeos falhados não eram devolvidos, o processamento parava de vez se o RabbitMQ reiniciasse, e os vídeos verticais de telemóvel saíam desfeitos. A rapidez permitiu também comparar alternativas com medições, em vez de opiniões. Três modelos de matrículas foram experimentados em 20 fotografias antes de escolher um:

#tab-junta([Comparação de modelos YOLOv9 de matrículas], tabela(colunas: (1fr, 2fr, 1fr),
  [Modelo], [Fotografias com matrícula encontrada], [Tempo por foto],
  [t-384], [7, e 1 falsa deteção], [41 ms],
  [*t-640 (escolhido)*], [*8*], [*135 ms*],
  [s-608], [9], [388 ms],
))

A comparação foi feita na CPU local, com fotografias do Wikimedia Commons e confiança mínima de 0,25. Como não há anotações, os resultados foram verificados a olho.

*Onde falhou.* Houve erros que só os testes ou o uso real mostraram:
- a primeira versão do corte de silêncios usava uma expressão que o ffmpeg do contentor rejeita acima de 100 termos;
- o reenquadramento falhava em vídeos sem mudanças de plano, o caso mais comum, e foi apanhado logo na primeira execução dos testes;
- um teste do agente concluía que um rosto anonimizado continuava visível, quando o detetor reagia apenas à mancha. A imagem mostrou que o erro estava no teste;
- o `trim` recusava o fim do vídeo por causa de um arredondamento no editor. Nenhum teste cobria o caso, que só apareceu quando usei a aplicação com um vídeo real.

*O que retiro.* A confiança no resultado veio de duas fontes que se completam: testes automáticos com ffmpeg e modelos reais, em vez de simulações, e o uso da aplicação com vídeos reais. Os testes apanharam erros que eu não veria a usar a aplicação, e o uso mostrou um erro que os testes não cobriam.
