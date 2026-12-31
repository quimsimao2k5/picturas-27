#import "../componentes.typ": *
#import "../diagramas.typ": componentes, sequencia

= Arquitetura e integração

== Vista de componentes

#figure(caption: [Vista de componentes depois da integração], componentes)

*Legenda:* #cor(novo)[novo], #cor(alterado)[alterado] e #cor(base)[inalterado]. A tracejado, o código partilhado. As ferramentas leem e escrevem no volume `image_data`. Omitem-se as bases de dados, o armazenamento S3 e o serviço de subscrições, que não mudam.

A mensagem que `projects` envia para um vídeo continua a ser *uma só*, com o pipeline inteiro. Mudam a fila para onde vai e o que acontece dentro do worker. As imagens continuam a ter um serviço e uma fila por ferramenta.

== Decisões arquiteturais

#decisao("DA-01", "Três filas de vídeo, um só programa", [PLAT-001],
  [Na base, um único worker trata um vídeo de cada vez. Na Fase 2, o meu grupo mediu 141 s de espera para um vídeo curto atrás de uma transcrição.],
  [Cada vídeo vai inteiro para uma de três filas (`video_fast`, `video_subtitles`, `video_vision`), escolhida pelo trabalho mais lento do seu pipeline. A mesma imagem Docker corre três vezes, e só muda a variável `VIDEO_QUEUE`.],
  [_(a)_ Serviços separados por tipo de operação, como na Fase 2 do meu grupo: obriga a partir cada vídeo em etapas, com ficheiros intermédios e várias codificações. _(b)_ Só mais réplicas do mesmo worker: bastam alguns vídeos pesados para as ocupar todas. _(c)_ Kubernetes com KEDA, ou GPU _serverless_: melhor elasticidade, mas obriga a converter dezenas de serviços e a substituir o volume partilhado, por um ganho pequeno, já que estas funcionalidades correm bem em CPU.],
  [A espera de uma edição rápida desce para cerca de 1 s. Qualquer worker sabe correr qualquer pipeline. Como cada fila tem o seu serviço, o worker de visão pode vir a correr numa máquina com GPU sem mexer nos outros.],
  [Dois vídeos pesados do mesmo tipo continuam a esperar um pelo outro, o que se resolve com réplicas (`VIDEO_*_REPLICAS`). Os três serviços partilham a imagem, por isso uma dependência partida afeta todos.],
  [`0146dc8`])

#decisao("DA-02", "Cada vídeo num processo supervisionado", [PLAT-002, 004, 005],
  [O worker processava dentro da função que recebe a mensagem: durante minutos, não ouvia cancelamentos nem respondia ao RabbitMQ, e por isso a verificação da ligação (_heartbeat_) estava desligada.],
  [O ciclo do RabbitMQ arranca um processo filho por vídeo (`job.py`), no seu próprio grupo de processos, e vigia-o. Os cancelamentos chegam por um _exchange fanout_ (`picturas_control`). Um pedido educado de paragem é seguido, ao fim de 5 s, de uma paragem forçada.],
  [_(a)_ Uma _thread_: não se consegue parar à força nem protege da falta de memória. _(b)_ Verificar um sinal entre fotogramas: não funciona durante uma transcrição.],
  [O worker sobrevive a falhas do vídeo e liberta a memória no fim.],
  [Paga-se o arranque de um processo e o carregamento dos modelos em cada vídeo.],
  [`0169f5c`, `db9e3b3`])

#decisao("DA-03", "Filas quorum com limite de tentativas", [PLAT-005, 006],
  [Uma mensagem que matasse o worker voltava à fila para sempre.],
  [As filas de vídeo passam a _quorum_, com 3 tentativas. Depois disso, a mensagem vai para `video_failed_queue`, que `projects` lê como erro. As mensagens _premium_ levam prioridade alta.],
  [Contar tentativas na base de dados: duplica o que o RabbitMQ já faz. Uma fila só para _premium_: precisaria de mais workers.],
  [Um vídeo problemático não bloqueia a fila, e o utilizador recebe um erro.],
  [Os argumentos de uma fila existente não podem mudar: ao atualizar uma instalação antiga é preciso apagar as filas (está no `AGENTS.md`).],
  [`0169f5c`, `db9e3b3`])

#decisao("DA-04", "Quota registada por execução", [PLAT-002, 003; SIL-004; ANON-007; REFR-006],
  [As operações dos vídeos nunca eram devolvidas. Cancelamento, falha e resultado podem chegar quase ao mesmo tempo.],
  [O débito continua a ser feito no pedido, mas fica registado num documento `Run`. Tudo o que devolve operações passa por `runs.js`, que as retira do `Run` de forma atómica. O worker indica em `unused_ops` quantas ferramentas não mudaram nada.],
  [Debitar só no fim: permitiria lançar vários pedidos em paralelo acima da quota.],
  [Nenhuma operação é devolvida duas vezes.],
  [Se o serviço `users` estiver em baixo, a devolução é tentada 3 vezes e depois só fica registada no log.],
  [`db9e3b3`, `a0d5b46`])

#decisao("DA-05", "Cortar silêncios como etapa do worker", [SIL-003, 005, 008],
  [Os cortes mudam o tempo do vídeo, ao contrário dos efeitos por fotograma.],
  [A remoção é uma etapa ordenada, como as legendas. Os cortes são alinhados com a grelha de fotogramas, para que som e imagem percam exatamente o mesmo. Os efeitos visuais correm depois do corte, numa só passagem e sobre menos fotogramas.],
  [Um serviço próprio, como no PL2-G6: obrigaria a mais uma codificação e a coordenar etapas no `projects`.],
  [Uma só codificação para o corte e os efeitos contíguos, sem alterar o `projects` além da validação.],
  [Um `trim` posto depois usa os tempos do vídeo já cortado, o que está documentado.],
  [`1f2afbe`])

#decisao("DA-06", "Módulo de visão partilhado, com modelos locais", [ANON-002, 005, 010; REFR-003, 008],
  [Anonimizar e reenquadrar precisam da mesma deteção, em imagens e em vídeos.],
  [`Tools/vision/` contém os modelos, o seguimento e as regras. É usado pelo worker de vídeo e pelos dois serviços de imagem. Os modelos, com 8 MB no total e licença MIT, estão no repositório.],
  [_(a)_ O vídeo chamar o serviço de imagem fotograma a fotograma: milhares de mensagens por vídeo e nenhuma noção de movimento. _(b)_ Uma API externa: custo e envio de rostos para fora. _(c)_ Descarregar os modelos no arranque: falha sem rede.],
  [Uma só implementação para manter, sem rede nem custos externos.],
  [As regras de validação repetem-se em JavaScript no `projects`, para recusar cedo.],
  [`7af2136`, `a0d5b46`, `2d813b0`])

#decisao("DA-07", "Anonimizar em duas passagens, sobre o original", [ANON-003, 006, 009],
  [Detetar em todos os fotogramas é lento, e detetar só em alguns deixa falhas. O PL2-G5 assumia até 2 fotogramas a descoberto (A9).],
  [Uma primeira passagem analisa cerca de 10 fotogramas por segundo e liga as deteções em percursos. Entre deteções a posição é interpolada, e cada percurso começa meio segundo antes e acaba meio segundo depois. A segunda passagem esconde as zonas no fotograma original, antes dos outros efeitos.],
  [Uma só passagem com a última caixa conhecida: não cobre o que aparece entre duas análises. Aplicar na posição do pipeline: uma binarização anterior impediria a deteção.],
  [O alvo fica coberto também entre deteções. A posição da ferramenta no pipeline não altera o que fica escondido.],
  [O vídeo é descodificado duas vezes.],
  [`7af2136`, `062ee2a`])

#decisao("DA-08", "Câmara virtual planeada antes de cortar", [REFR-003, 004, 007],
  [Seguir o rosto fotograma a fotograma dá uma imagem tremida; suavizar em tempo real faz a câmara chegar atrasada.],
  [A primeira passagem recolhe os rostos e as mudanças de plano. Com o vídeo todo conhecido, escolhe-se o sujeito de cada plano (o rosto maior durante mais tempo), ignoram-se movimentos inferiores a 8 % do corte e suaviza-se o percurso nos dois sentidos do tempo, o que não introduz atraso. O corte é aplicado na posição da ferramenta, porque muda o tamanho da imagem.],
  [_(a)_ Corte ao centro (origem): perde o sujeito. _(b)_ Zona mais saliente, como o `cut_ai`: instável entre fotogramas. _(c)_ Posições marcadas pelo utilizador (PL3-G7): trabalho manual em cada vídeo. _(d)_ Detetar quem fala: exigiria cruzar som e imagem, fora do tempo disponível.],
  [Movimento suave e sem atraso, com corte imediato quando o plano muda.],
  [O vídeo é descodificado duas vezes. Segue apenas rostos. Legendas postas antes são cortadas, e a interface avisa.],
  [`062ee2a`])

#figure(caption: [Câmara virtual em quatro instantes de um vídeo de teste],
  image("../images/camara.png", width: 84%))

Em cada par da figura, à esquerda está o original com a janela de corte a vermelho, e à direita o resultado em 9:16. O retrato é de domínio público (Wikimedia Commons), sobre um fundo sintético.

== Sequência: reenquadrar um vídeo

#figure(caption: [Sequência do reenquadramento de um vídeo], block(width: 80%, sequencia))

A figura inclui o cancelamento e a morte do worker. A anonimização segue o mesmo percurso.

== Regras de integração no pipeline e no lote

#tab-junta([Comportamento de cada ferramenta], tabela(colunas: (1.5fr, 1.4fr, 1.6fr, 1.6fr),
  [Regra], [Silêncios], [Anonimizar], [Reenquadrar],
  [Media], [Vídeo; imagens ignoram], [Imagem e vídeo], [Imagem e vídeo],
  [Fila de vídeo], [Rápida], [Visão], [Visão],
  [Posição no pipeline], [Conta para `trim`, `speed` e legendas], [Indiferente], [Conta para borda, cortes e legendas],
  [Repetição], [Permitida], [Permitida], [Uma por pipeline],
  [Com legendas], [Pela ordem escolhida], [Fila de legendas], [Deve vir antes; há aviso],
  [Com extração de fotogramas], [Sempre antes], [Sempre antes], [Sempre antes],
  [Sem efeito], [Aviso e devolução], [Aviso e devolução em vídeo], [Aviso; devolução se já tem o formato],
))
