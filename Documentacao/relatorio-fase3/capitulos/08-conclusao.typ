#import "../componentes.typ": *

= Conclusão

O PictuRAS passa a remover silêncios, a anonimizar rostos e matrículas e a reenquadrar seguindo o sujeito, com as duas últimas também em imagens. As três funcionam no pipeline e no lote, respeitam quotas e limites, e são testadas da regra isolada à aplicação completa. A base ficou também mais robusta: cancelar pára mesmo o trabalho, as falhas não custam operações e uma edição rápida já não espera por uma transcrição.

*O que ficou por fazer.* A revisão manual dos cortes de silêncio e as barras no reenquadramento foram deixadas de fora por não encaixarem no modelo de pipeline ou no problema escolhido. Substituir os efeitos por filtros nativos do ffmpeg reduziria o tempo de cada vídeo, mas ficou para depois por não ser necessário às três funcionalidades. Kubernetes e GPU _serverless_ foram analisados e ficam como evolução.

*Lições aprendidas.*
- Integrar custa mais do que implementar: a parte maior do esforço esteve nas quotas, nos cancelamentos e nas combinações, e não nos algoritmos.
- Uma decisão simples pode bastar. Três filas com o mesmo programa resolveram a espera sem dividir o worker em vários serviços.
- Usar a aplicação com ficheiros reais mostrou problemas que os testes automáticos não tinham mostrado.

#falta[Rever as lições aprendidas e pô-las nas tuas palavras.]
