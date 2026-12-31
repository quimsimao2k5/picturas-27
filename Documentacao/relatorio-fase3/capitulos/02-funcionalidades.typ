#import "../componentes.typ": *

= Funcionalidades escolhidas

#tab([Funcionalidades, origem e estado final], tabela(colunas: (1.1fr, 1.1fr, 2.6fr, 0.9fr),
  [Funcionalidade], [Origem], [Reaproveitado · adaptado · reescrito], [Estado],
  [*UC-F3-01* Remover silêncios \ (vídeo)], [PL2-G6/UC-VID-001],
  [*Reaproveitado:* perfis, intervalos das opções e regras de deteção (margem, mínimo, junção a 0,1 s, 95 %). \ *Adaptado:* análise e corte com ffmpeg, agora dentro do worker de vídeo. \ *Não integrado:* revisão manual dos cortes e limite de análises.],
  [Completa],
  [*UC-F3-02* Anonimizar rostos e matrículas \ (imagem e vídeo)], [PL2-G5/UC-VID-004 \ PL2-G6/UC-VID-003],
  [*Reaproveitado:* detetor YuNet e margem de 20 % (PL2-G5). \ *Adaptado:* estilos e três intensidades, aviso e devolução quando nada é encontrado (PL2-G6). \ *Reescrito:* deteção de matrículas (modelo YOLOv9 em vez de cascata de Haar), seguimento e versão para imagens.],
  [Completa],
  [*UC-F3-03* Reenquadrar seguindo o sujeito \ (imagem e vídeo)], [PL3-G1/UC-VID-005 \ (comparado com PL3-G7/UC-VID-002)],
  [*Adaptado:* mudança de proporção e corte centrado, que passa a ser o recurso quando não há rostos. \ *Novo:* seguimento automático do sujeito, que o grupo adiou para a Fase 3 (questão Q1), e versão para imagens. \ *Não integrado:* barras pretas e resoluções predefinidas.],
  [Completa],
))

== Justificação da escolha

*Interesse para os stakeholders.* Quem grava aulas ou tutoriais poupa a edição manual de cada pausa. Quem publica vídeos com terceiros precisa de proteger rostos e matrículas. Quem publica em várias redes precisa do mesmo conteúdo em proporções diferentes. Para o proprietário do sistema, são operações com valor claro para os planos _free_ e _premium_, e sem custos de serviços externos.

*Articulação entre si e com a base.* As três encadeiam-se num caso real: cortar as pausas de uma entrevista, esconder quem passa ao fundo, reenquadrar para vertical e legendar. A anonimização e o reenquadramento partilham o mesmo módulo de visão, e as duas fazem sentido também em imagens, como as ferramentas polimórficas da base.

*Escolha das equipas de origem.* O PL2-G6 é a origem que as diretrizes indicam para a remoção de silêncios. Na anonimização, o PL2-G5 usava um detetor de rostos neuronal (YuNet), mais robusto do que as cascatas de Haar do PL2-G6, que por sua vez era o único a cobrir matrículas. No reenquadramento, o PL3-G1 deixou identificado, e por resolver, o problema mais interessante: seguir o sujeito.

As diretrizes indicam também o PL3-G7/UC-VID-002 (_Pan & Crop_) como origem do reenquadramento. Nessa proposta, já implementada pela equipa, é o utilizador que marca a posição da moldura em vários instantes (_keyframes_), e o sistema interpola em linha reta entre eles. Dá mais controlo, mas exige trabalho manual em cada vídeo, o que não encaixa num pipeline aplicado a todos os media do projeto. Por isso, a origem é o PL3-G1, com o seguimento automático como novidade. A especificação do PL3-G7 foi consultada depois da implementação, para comparação, e não foi usado código dessa equipa.

*Complexidade.* Nenhuma se reduz a um filtro do ffmpeg. Exigem, respetivamente, cortar som e imagem sem os dessincronizar, seguir objetos entre fotogramas e planear o movimento de uma câmara virtual.
