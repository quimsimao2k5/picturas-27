#import "../componentes.typ": *

= Conclusão

O PictuRAS passa a remover silêncios, a anonimizar rostos e matrículas e a reenquadrar seguindo o sujeito, com as duas últimas também em imagens. As três funcionam no pipeline e no lote, respeitam quotas e limites, e são testadas da regra isolada à aplicação completa. A base ficou também mais robusta: cancelar pára mesmo o trabalho, as falhas não custam operações e uma edição rápida já não espera por uma transcrição.

*O que ficou por fazer.* A revisão manual dos cortes de silêncio e as barras no reenquadramento foram deixadas de fora por não encaixarem no modelo de pipeline ou no problema escolhido. Substituir os efeitos por filtros nativos do ffmpeg reduziria o tempo de cada vídeo, mas ficou para depois por não ser necessário às três funcionalidades. Kubernetes e GPU _serverless_ foram analisados e ficam como evolução.

*Lições aprendidas.*
- *Vale a pena questionar a primeira solução.* Comecei por propor dividir o worker de vídeo, como na Fase 2. Ao pedir alternativas e comparar os custos, incluindo os de Kubernetes, cheguei a uma solução mais simples: três filas com o mesmo programa. A solução também não fecha portas. Com o trabalho de visão numa fila própria, esse worker pode passar, no futuro, para uma máquina com GPU, desde que o volume partilhado seja trocado pelo armazenamento S3.
- *Integrar custa mais do que implementar.* Grande parte do trabalho esteve nas quotas, nos cancelamentos, nas falhas e nas combinações entre ferramentas, e não só nos algoritmos.
- *Os testes não substituem o uso real.* Bastou experimentar com vídeos reais para aparecerem um envio demasiado lento e um `trim` recusado, que os testes não tinham mostrado.
- *Com um agente, muda o papel de quem desenvolve.* Escrever código deixa de ser o mais demorado. Passa a pesar mais definir bem o problema, escolher entre alternativas e confirmar que o resultado é o pretendido. Ter o contexto escrito (`AGENTS.md` e `PROGRESS.md`) foi essencial para manter a coerência entre sessões.
