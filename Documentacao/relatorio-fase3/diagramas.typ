#import "@preview/fletcher:0.5.8" as fletcher: diagram, node, edge
#import "@preview/chronos:0.2.1"
#import "componentes.typ": novo, alterado, base

#let componentes = {
  set text(size: 7.6pt)
  set par(justify: false, leading: 0.45em)
  let c(pos, corpo, cor: base, w: 27mm, h: 11mm, ..r) = node(pos, align(center, corpo), fill: cor, stroke: 0.6pt + luma(110),
    corner-radius: 2pt, width: w, height: h, inset: 3pt, ..r)
  diagram(spacing: (4.5mm, 8mm), edge-stroke: 0.6pt + luma(60), mark-scale: 70%,
    c((0, 0), [*nginx* \ entrada única], name: <nginx>),
    c((1, 0), [*frontend* \ 2 painéis novos + silêncios], cor: alterado, w: 33mm, name: <front>),
    c((2, 0), [*wsGateway* \ reencaminha `notice`], cor: alterado, w: 31mm, name: <ws>),
    c((0, 1), [*apiGateway*], name: <api>),
    c((1, 1), [*projects* \ validação, filas, `Run`], cor: alterado, w: 33mm, name: <proj>),
    c((2, 1), [*users* \ devolução atómica], cor: alterado, w: 31mm, name: <users>),
    c((1, 2), [*RabbitMQ* \ filas quorum, `picturas_control`, `video_failed_queue`], cor: alterado, w: 50mm, h: 12mm, name: <mq>),
    c((0, 3), [*Ferramentas de imagem* \ base], h: 12mm, w: 31mm, name: <img>),
    c((1, 3), [*video_fast_tool* \ efeitos, silêncios, fotogramas], cor: alterado, w: 37mm, h: 12mm, name: <fast>),
    c((2, 3), [*video_subtitles_tool* \ legendas], cor: alterado, w: 33mm, h: 12mm, name: <subs>),
    c((3, 3), [*video_vision_tool* \ anonimizar, reenquadrar], cor: alterado, w: 34mm, h: 12mm, name: <vis>),
    c((0, 4), [*anonymize_tool* \ *reframe_tool* \ (imagens)], cor: novo, w: 31mm, h: 14mm, name: <imgnew>),
    c((3, 4), [*Tools/vision* \ módulo partilhado: deteção, seguimento, regras], cor: novo, w: 34mm, h: 14mm, name: <vision>),
    edge(<nginx>, <front>, "-|>"), edge(<nginx>, <api>, "-|>"), edge(<nginx.north>, (0, -0.55), (2, -0.55), <ws.north>, "-|>"),
    edge(<api>, <proj>, "-|>"), edge(<proj>, <users>, "-|>"),
    edge(<proj>, <mq>, "<|-|>"), edge(<mq.east>, (2.6, 2), (2.6, 0), <ws.east>, "-|>"),
    edge(<mq>, <img>, "<|-|>"), edge(<mq>, <fast>, "<|-|>"), edge(<mq>, <subs>, "<|-|>"), edge(<mq>, <vis>, "<|-|>"),
    edge(<mq.west>, (-0.62, 2), (-0.62, 4), <imgnew.west>, "<|-|>"),
    edge(<vis>, <vision>, "--|>"), edge(<imgnew>, <vision>, "--|>"),
  )
}

#let sequencia = {
  set text(size: 10.5pt)
  chronos.diagram(width: 100%, {
    import chronos: *
    _par("U", display-name: "Browser")
    _par("P", display-name: "projects")
    _par("Q", display-name: "users")
    _par("R", display-name: "RabbitMQ")
    _par("W", display-name: "video_vision_tool")
    _par("J", display-name: "job.py")
    _seq("U", "P", comment: [Apply])
    _seq("P", "P", comment: [valida pipeline])
    _seq("P", "Q", comment: [debita operações])
    _seq("P", "P", comment: [cria `Run`])
    _seq("P", "R", comment: [1 mensagem por vídeo])
    _seq("R", "W", comment: [entrega, sem ack])
    _seq("W", "J", comment: [arranca com prazo])
    _seq("J", "J", comment: [deteta e planeia])
    _seq("J", "J", comment: [corta e codifica])
    _seq("J", "W", comment: [progresso], dashed: true)
    _seq("W", "U", comment: [`video-progress` (via `ws_queue`)], dashed: true)
    _alt("sucesso", {
      _seq("W", "R", comment: [resultado, `notice`, `unused_ops`; ack])
      _seq("R", "P", comment: [`project_queue`])
      _seq("P", "Q", comment: [devolve o que não mudou nada])
      _seq("P", "U", comment: [`process-update`], dashed: true)
    }, "cancelado", {
      _seq("U", "P", comment: [Cancel])
      _seq("P", "R", comment: [`picturas_control` (fanout)])
      _seq("R", "W", comment: [`cancel`])
      _seq("W", "J", comment: [SIGTERM; SIGKILL após 5 s])
      _seq("P", "Q", comment: [devolve tudo, uma só vez])
    }, "worker morre", {
      _seq("R", "W", comment: [volta a entregar (até 3 tentativas)])
      _seq("R", "P", comment: [`video_failed_queue`: erro 2009])
      _seq("P", "Q", comment: [devolve as operações])
    })
  })
}
