#import "../componentes.typ": *

= Testes e rastreabilidade

== Estratégia e ambiente

#tab-junta([Testes automáticos e últimos resultados (31 de dezembro de 2026)], tabela(colunas: (1.5fr, 2.6fr, 0.8fr, 0.8fr, 0.9fr),
  [Conjunto], [O que cobre], [Na base], [Agora], [Resultado],
  [Worker de vídeo e serviços de imagem (`pytest`)], [Unidade e integração, com ffmpeg e modelos de visão reais; só o reconhecimento de fala é simulado], [74], [212], [212 passam],
  [`projects` (`node:test`)], [Validação, escolha da fila, quota, reconexão], [8], [28], [28 passam],
  [Ponta a ponta (`tests/e2e`)], [API pública e eventos de uma instalação completa, com contas criadas e apagadas pelo teste], [0], [15], [15 passam],
))

Os dois primeiros conjuntos correm localmente. Os testes ponta a ponta correm contra a aplicação completa, numa VM `e2-standard-4` (4 vCPU, 16 GB, sem GPU). *Regressão:* todos os testes que existiam na base continuam no conjunto e passam.

== Testes manuais

Além dos testes automáticos, experimentei as três funcionalidades no browser, com vídeos descarregados da Internet. As figuras mostram o editor antes de aplicar a ferramenta e o resultado depois.

#tab-junta([Testes manuais no browser], tabela(colunas: (2.1cm, 1.5fr, 2.6fr),
  [ID], [Vídeo], [O que se observou],
  [TST-MAN-01], [Som com pausas, 78 s], [A duração desce de 1:18 para 0:54, ou seja, foram cortados cerca de 24 s de silêncio.],
  [TST-MAN-02], [Uma pessoa e um carro], [O rosto e a matrícula ficam desfocados, e o resto da cena continua nítido. O vídeo passa de 1:30 para 1:00 porque o pipeline tinha também uma ferramenta que o encurtou.],
  [TST-MAN-03], [Trânsito com muitos carros, 60 s], [No instante mostrado, as matrículas legíveis ficam desfocadas. As dos carros distantes já não se liam no original.],
  [TST-MAN-04], [Rua com muitas pessoas, 117 s], [Os rostos virados para a câmara ficam em píxeis, mesmo com vários ao mesmo tempo e alguns com máscara.],
  [TST-MAN-05], [Vídeo horizontal, para 4:5], [O resultado ocupa toda a altura, sem deformar. Sem rosto visível, o corte fica ao centro.],
  [TST-MAN-06], [Vídeo vertical de paisagem, para 16:9], [O resultado ocupa toda a largura, sem barras pretas nem deformação, com corte ao centro.],
  [TST-MAN-07], [Pessoa a falar, à direita do centro, para 9:16], [O corte fica centrado na pessoa. Um corte ao centro da imagem passaria a meio da cara. A duração muda porque o pipeline tinha também uma ferramenta que encurtou o vídeo.],
  [TST-MAN-08], [Pessoa a dançar, vertical, para 16:9 (vídeo gerado por IA)], [Quando a pessoa se baixa, o corte desce com ela: a fechadura da porta, que não se vê no início, aparece aos 4 s, e a cara continua enquadrada.],
))

#let par-imagens(..nomes) = grid(columns: (1fr, 1fr), gutter: 6pt,
  ..nomes.pos().map(n => (image("../images/testes/" + n + "-antes.jpg", width: 100%), image("../images/testes/" + n + "-depois.jpg", width: 100%))).flatten())

#figure(image("../images/testes/editor.jpg", width: 55%), caption: [Editor com o reenquadramento no pipeline])

#figure(par-imagens("silencios"), caption: [Remoção de silêncios: duração no leitor, antes (1:18) e depois (0:54)])

#figure(par-imagens("pessoa-carro", "carros", "pessoas"), caption: [Anonimização: antes (à esquerda) e depois (à direita)])

#figure(par-imagens("vertical", "horizontal"), caption: [Reenquadramento sem rostos, para 4:5 e para 16:9: antes (à esquerda) e depois (à direita)])

#figure(par-imagens("pessoa"), caption: [Reenquadramento para 9:16 de uma pessoa fora do centro: antes e depois])

#figure(grid(columns: (1fr, 1fr, 1fr), gutter: 6pt,
  ..("danca-antes", "danca-inicio", "danca-4s").map(n => image("../images/testes/" + n + ".jpg", width: 100%))),
  caption: [Reenquadramento para 16:9 a seguir a cara: original, resultado no início e resultado aos 4 s])

Estes testes confirmam o comportamento visível nos instantes mostrados, e não uma taxa de deteção. No reenquadramento, os dois primeiros vídeos mostram o corte ao centro, usado quando não há rostos, e os dois últimos mostram o corte a acompanhar a pessoa.

== Medições

#tab-junta([Requisitos com valor medido (na VM, salvo indicação)], tabela(colunas: (1fr, 1.3fr, 2.6fr, 0.9fr),
  [Requisito], [Alvo], [Medido], [Resultado],
  [PLAT-001], [Começa em < 5 s], [Cerca de 1 s de espera; 14,8 a 16,3 s no total durante uma transcrição (3 vezes), contra 10,3 s sozinho], [Cumprido],
  [SIL-007], [Análise ≤ 0,03×; total ≤ 1,5×], [0,008× e 0,23× (30 s a 720p, máquina local de 2 CPU, 1 vez)], [Cumprido],
  [ANON-009], [≤ 3×], [3,0× e 3,2× (10 s a 720p, 2 vezes, do pedido ao resultado)], [*Quase: não cumprido numa das vezes*],
  [REFR-009], [≤ 3×], [1,7× (10 s a 720p, 1 vez, do pedido ao resultado)], [Cumprido],
  [REFR-004], [Sem saltos], [0 píxeis de movimento com o rosto só a tremer; variação máxima de 0,4 píxeis por fotograma na velocidade], [Cumprido],
))

Para comparação, só alterar o brilho do mesmo vídeo de 10 s demora 10,7 s. São poucas repetições: servem para verificar ordens de grandeza, e não como avaliação de desempenho.

== Matriz de rastreabilidade

Os testes estão agrupados por identificador. Abreviaturas: `V/` = `Tools/video/tests/`, `P/` = `projects/tests/`, `E/` = `tests/e2e/`.

#tab([Testes], tabela(colunas: (0.9fr, 2.3fr, 2.2fr),
  [ID], [O que verifica], [Onde],
  [TST-SIL-01], [Opções, margens, mínimo, estalidos, quase só silêncio], [`V/test_silence.py`, `P/remove-silences.test.js`],
  [TST-SIL-02], [Som e imagem juntos, áudio que começa tarde, 150 cortes], [`V/test_silence.py`],
  [TST-SIL-03], [Ordem no pipeline, pré-visualização, sem efeito, extração de fotogramas], [`V/test_silence.py`],
  [TST-SIL-04], [Lote com imagens; opções recusadas], [`E/test_videos.py`],
  [TST-ANON-01], [Opções, deteções reais, alvo irreconhecível, resto igual], [`V/test_anonymize.py`, `P/anonymize.test.js`],
  [TST-ANON-02], [Percursos com falhas, cruzamentos, ruído], [`V/test_anonymize.py`],
  [TST-ANON-03], [Vídeo: todos os fotogramas, efeitos e tempo, nada encontrado, telemóvel], [`V/test_anonymize.py`],
  [TST-ANON-04], [Serviço de imagens: transparência, EXIF, erros], [`V/test_anonymize_image.py`],
  [TST-ANON-05], [Imagem e vídeo juntos, devolução, cancelamento, recusas], [`E/test_anonymize.py`],
  [TST-REFR-01], [Opções, tamanho e posição do corte, vários rostos], [`V/test_reframe.py`, `P/reframe.test.js`],
  [TST-REFR-02], [Percurso da câmara: imóvel, sem atraso, escolha do sujeito, espera], [`V/test_reframe.py`],
  [TST-REFR-03], [Vídeo: rosto em movimento, mudança de plano, sem rostos, mesma proporção, combinações], [`V/test_reframe.py`],
  [TST-REFR-04], [Serviço de imagens: rosto, transparência, EXIF, erros], [`V/test_reframe_image.py`],
  [TST-REFR-05], [Imagem e vídeo juntos, avisos, devolução, recusas], [`E/test_reframe.py`],
  [TST-PLAT-01], [Escolha da fila; edição rápida durante uma transcrição], [`P/video-lanes.test.js`, `E/test_videos.py`],
  [TST-PLAT-02], [Processo supervisionado: resposta, paragem, prazo, morte], [`V/test_job.py`],
  [TST-PLAT-03], [Devolução única, falha parcial, prioridade _premium_], [`P/runs.test.js`, `E/test_runs.py`],
  [TST-PLAT-04], [Limite de tentativas, mensagens falhadas, reconexão], [`P/worker-messages.test.js`, `P/rabbit-reconnect.test.js`],
  [TST-PLAT-05], [Falhas provocadas na VM (manual)], [Secção 5],
  [TST-PLAT-06], [Regressão: testes da base], [`V/test_video_processor.py`, `V/test_subtitles.py`, `V/test_frame_extraction.py`, `P/`],
  [TST-MAN-01 a 08], [Uso das três funcionalidades no browser (manual)], [Secção 7.2],
))

#let vp = `video_processor.py`
#tab([Requisito → componente → decisão → teste → resultado], tabela(colunas: (1.1fr, 2.2fr, 0.8fr, 1.6fr, 0.9fr),
  [Requisito], [Componentes], [Decisão], [Testes], [Resultado],
  [SIL-001], [`silence.py`, `utils/video.js`, `remove-silences-tool.tsx`], [DA-05], [TST-SIL-01, 04], [Passa],
  [SIL-002], [`silence.py`], [DA-05], [TST-SIL-01; TST-MAN-01], [Passa],
  [SIL-003], [`silence.py`], [DA-05], [TST-SIL-02], [Passa],
  [SIL-004], [`silence.py`, `runs.js`], [DA-04], [TST-SIL-01, 03, 04], [Passa],
  [SIL-005], [#vp, `utils/video.js`], [DA-05], [TST-SIL-03, 04], [Passa],
  [SIL-006], [#vp], [DA-05], [TST-SIL-03, 04], [Passa],
  [SIL-007], [`silence.py`], [DA-05], [Medição], [Passa],
  [SIL-008], [`silence.py`], [DA-05], [TST-SIL-02], [Passa],
  [ANON-001], [`vision/hide.py`, `utils/video.js`, `anonymize-tool.tsx`], [DA-06], [TST-ANON-01, 05], [Passa],
  [ANON-002], [`vision/detect.py`], [DA-06], [TST-ANON-01; TST-MAN-02 a 04], [Passa],
  [ANON-003], [`vision/track.py`, `video/anonymize.py`], [DA-07], [TST-ANON-02, 03], [Passa],
  [ANON-004], [`vision/hide.py`], [DA-07], [TST-ANON-01], [Passa],
  [ANON-005], [`Tools/anonymize/`], [DA-06], [TST-ANON-04, 05], [Passa],
  [ANON-006], [#vp], [DA-07], [TST-ANON-03], [Passa],
  [ANON-007], [`video/anonymize.py`, `runs.js`], [DA-04], [TST-ANON-03, 05], [Passa],
  [ANON-008], [#vp], [DA-07], [TST-ANON-03, 05], [Passa],
  [ANON-009], [`video/sampling.py`], [DA-07], [Medição], [*Parcial*],
  [ANON-010], [`vision/models/`], [DA-06], [Inspeção; TST-ANON-05], [Passa],
  [REFR-001], [`vision/reframe.py`, `utils/video.js`, `reframe-tool.tsx`], [DA-08], [TST-REFR-01, 05], [Passa],
  [REFR-002], [`vision/reframe.py`], [DA-08], [TST-REFR-01; TST-MAN-05, 06], [Passa],
  [REFR-003], [`video/reframe.py`, `vision/track.py`], [DA-08], [TST-REFR-01, 02, 03; TST-MAN-07, 08], [Passa],
  [REFR-004], [`video/reframe.py`, `video/sampling.py`], [DA-08], [TST-REFR-02, 03], [Passa],
  [REFR-005], [`video/reframe.py`], [DA-08], [TST-REFR-03, 05; TST-MAN-05, 06], [Passa],
  [REFR-006], [`video/reframe.py`, `runs.js`], [DA-04], [TST-REFR-03, 05], [Passa],
  [REFR-007], [#vp], [DA-08], [TST-REFR-03], [Passa],
  [REFR-008], [`Tools/reframe/`], [DA-06], [TST-REFR-04, 05], [Passa],
  [REFR-009], [`video/reframe.py`], [DA-08], [Medição], [Passa],
  [PLAT-001], [`utils/video.js`, `docker-compose.yaml`], [DA-01], [TST-PLAT-01], [Passa],
  [PLAT-002], [`video.py`, `job.py`, `runs.js`], [DA-02, 04], [TST-PLAT-02, 03], [Passa],
  [PLAT-003], [`routes/projects.js`, `runs.js`], [DA-04], [TST-PLAT-03], [Passa],
  [PLAT-004], [`job.py`, `docker-compose.yaml`], [DA-02], [TST-PLAT-02, 05], [Passa],
  [PLAT-005], [`definitions.json`, `project_msg.js`], [DA-03], [TST-PLAT-04, 05], [Passa],
  [PLAT-006], [`project_msg.js`], [DA-03], [TST-PLAT-03], [Passa],
  [PLAT-007], [`utils/rabbit_mq.js`], [DA-03], [TST-PLAT-04, 05], [Passa],
  [PLAT-008], [Todos], [—], [TST-PLAT-06], [Passa],
))

== Limitações e defeitos conhecidos

- *Deteção.* Escapam rostos virados, muito pequenos ou tapados, e matrículas distantes. Não é possível marcar uma zona à mão. A taxa de deteção não foi medida com dados anotados.
- *Ocultação.* O teste mostra que o detetor deixa de reconhecer o alvo, e não que seja impossível recuperá-lo. Para dados sensíveis deve usar-se a intensidade alta.
- *Reenquadramento.* No browser, o seguimento só foi experimentado com uma pessoa de cada vez; com várias, foi verificado nos testes automáticos. Segue só rostos e não sabe quem está a falar. Transições graduais entre planos são tratadas como movimento.
- *Imagens.* Se nada for encontrado, a imagem sai igual (ou cortada ao centro) sem aviso, e a operação não é devolvida.
- *Interface.* Não há testes automáticos do frontend. Os três painéis novos foram usados num browser, nos testes manuais.
- *Desempenho.* A anonimização fica no limite do alvo de 3× a duração.
