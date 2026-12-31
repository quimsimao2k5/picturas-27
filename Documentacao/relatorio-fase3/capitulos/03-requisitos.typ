#import "../componentes.typ": *

= Requisitos

As especificações de origem mantêm-se como referência. Esta secção apresenta só as diferenças e o conjunto final de requisitos, com prioridade _Must_ salvo indicação (S = _Should_).

== Regras comuns aos três casos de uso

- *Ator:* utilizador registado (_free_ ou _premium_), dono do projeto ou com permissão de edição. O utilizador anónimo não carrega vídeos nem usa as ferramentas avançadas de imagem.
- *Lote:* a ferramenta pertence ao projeto e aplica-se a todos os media compatíveis, e não a um vídeo escolhido, como nas origens.
- *Limites:* os da base (60 s e 100 MB no _free_; 600 s e 1 GB no _premium_), que substituem os de cada equipa.
- *Quota:* cada ferramenta aplicada a um media conta uma operação, devolvida se o resultado não for entregue ou, em vídeos, se a ferramenta não tiver mudado nada.
- *Encadeamento:* as três combinam-se entre si e com as ferramentas da base. As origens não o permitiam: PL2-G5/RN8 proibia-o, e PL2-G6/UC-VID-001/Q4 adiou-o.

== Casos de uso revistos

#tab([Diferenças dos casos de uso face à origem], tabela(colunas: (0.7fr, 2.4fr, 2.4fr),
  [Caso de uso], [Origem], [Versão revista],
  [*UC-F3-01* \ Remover silêncios],
  [Analisar, rever troço a troço, ajustar e só depois aplicar. Revisão guardada durante 7 dias. Máximo de 15 análises por dia.],
  [Escolher um perfil ou as opções, pré-visualizar o início já cortado e aplicar. Sem revisão: a pré-visualização diz quantas pausas há e quanto se poupa, sem gastar quota. \ _Exceções:_ sem som, sem pausas ou com mais de 95 % de silêncio, o vídeo fica igual, o motivo é mostrado e a operação é devolvida.],
  [*UC-F3-02* \ Anonimizar],
  [Só vídeo. No PL2-G5 só rostos, com deteção a cada 3 fotogramas e a ferramenta isolada no projeto.],
  [Imagem e vídeo, rostos e matrículas, em qualquer posição do pipeline. O seguimento cobre os fotogramas entre deteções e o meio segundo antes e depois. \ _Exceção:_ num vídeo sem nada para esconder, aviso e devolução. Com deteções, o utilizador é avisado de que deve rever o resultado.],
  [*UC-F3-03* \ Reenquadrar],
  [Escolher a resolução de saída e _Fit_ (barras) ou _Fill_ (corte ao centro), na exportação de uma timeline.],
  [Escolher a proporção (9:16, 4:5, 1:1 ou 16:9). O corte segue o rosto principal, com movimento suave. \ _Exceções:_ sem rostos, corte ao centro com aviso; se o vídeo já tem a proporção pedida, fica igual e a operação é devolvida.],
))

*Diagrama de casos de uso.* Entram três casos de uso, ligados ao utilizador registado e incluídos em "Aplicar ferramentas ao projeto" (UC04), que continua a ser o ponto comum de validação, quota e processamento. "Cancelar processamento" muda de comportamento: passa a parar o trabalho.

*Modelo de domínio.* Entra a entidade `Run`, a execução de um projeto: quem a pagou, quantas operações ainda podem ser devolvidas e quantas ferramentas avançadas foram pagas. Liga-se a `Project` e aos `Process` dessa execução, e desaparece quando os resultados são entregues.

== Requisitos funcionais e não funcionais

#let cab = ([ID], [Requisito], [Critério de aceitação], [Origem])
#let larg = (28mm, 2fr, 2.5fr, 1.5fr)

#tab([Requisitos da remoção de silêncios], tabela(colunas: larg, ..cab,
  [#box[REQ-F3-SIL-001]], [Configurar limiar, pausa mínima, margem e música de fundo, com três perfis.], [Fora de −60 a −20 dB, 0,3 a 5 s ou 0 a 1000 ms, guardar é recusado com o intervalo permitido.], [PL2-G6 SIL-001, 002],
  [#box[REQ-F3-SIL-002]], [Detetar as pausas, mantendo margem à volta da fala.], [A margem fica dos dois lados; a mínima conta depois da margem; um estalido não divide uma pausa.], [SIL-007, 008],
  [#box[REQ-F3-SIL-003]], [Cortar som e imagem nos mesmos instantes.], [Em cada corte, som e imagem diferem no máximo 1 fotograma; o original não muda.], [SIL-021 a 023],
  [#box[REQ-F3-SIL-004]], [Não alterar vídeos sem som, sem pausas ou quase só com silêncio.], [O motivo é mostrado e a operação é devolvida.], [SIL-005, 015],
  [#box[REQ-F3-SIL-005]], [Aplicar-se a todos os vídeos do projeto, por ordem no pipeline; as imagens ignoram-na.], [Num lote com vídeos e imagem, só os vídeos são cortados, e a extração de fotogramas usa o vídeo já cortado.], [Novo (Q4)],
  [#box[REQ-F3-SIL-006]], [Pré-visualizar o resultado sem gastar quota.], [Mostra os primeiros 3 s depois dos cortes e o tempo poupado.], [SIL-010 (parcial)],
  [#box[REQ-F3-SIL-007] \ (não funcional, S)], [Tempo proporcional à duração.], [Análise ≤ 0,03× e total ≤ 1,5× a duração, a 720p, só com CPU.], [SIL-028, 029],
  [#box[REQ-F3-SIL-008] \ (não funcional)], [Suportar muitos cortes.], [Um vídeo com 150 cortes é processado sem erro.], [Novo],
))

#tab([Requisitos da anonimização], tabela(colunas: larg, ..cab,
  [#box[REQ-F3-ANON-001]], [Escolher rostos, matrículas ou ambos, o estilo e a intensidade.], [Sem nenhum alvo, ou com valores desconhecidos, guardar é recusado.], [PL2-G5 BLUR-002, 009, 050; PL2-G6 BLUR-001],
  [#box[REQ-F3-ANON-002]], [Detetar rostos e matrículas sem serviços externos.], [Numa fotografia real de cada tipo, o alvo é encontrado e só ele.], [PL2-G5 BLUR-004; PL2-G6 BLUR-007],
  [#box[REQ-F3-ANON-003]], [Manter o alvo escondido em todos os fotogramas em que aparece.], [Com o alvo em movimento e a surgir entre duas análises, todos os fotogramas ficam cobertos.], [PL2-G6 BLUR-007],
  [#box[REQ-F3-ANON-004]], [Esconder o alvo sem alterar o resto.], [O detetor deixa de reconhecer o alvo nas três intensidades; fora da zona, os píxeis são iguais.], [PL2-G5 BLUR-005],
  [#box[REQ-F3-ANON-005]], [Aplicar-se também a imagens.], [Mantém a transparência e respeita a orientação EXIF.], [Novo],
  [#box[REQ-F3-ANON-006]], [Funcionar em qualquer posição do pipeline.], [Com efeitos antes ou depois, trim e velocidade, o alvo continua escondido.], [Novo (contra RN8)],
  [#box[REQ-F3-ANON-007]], [Avisar e devolver a operação se nada for encontrado num vídeo.], [Aviso mostrado e quota reposta.], [PL2-G5 BLUR-013; PL2-G6 BLUR-009],
  [#box[REQ-F3-ANON-008]], [Manter o som e a duração.], [O resultado tem áudio e o mesmo número de fotogramas.], [PL2-G6 BLUR-008],
  [#box[REQ-F3-ANON-009] \ (não funcional, S)], [Tempo limitado face à duração.], [≤ 3× a duração, a 720p, só com CPU.], [PL2-G6 BLUR-016],
  [#box[REQ-F3-ANON-010] \ (não funcional)], [Privacidade.], [Nenhum dado sai do sistema, e o utilizador é avisado de que a deteção pode falhar.], [PL2-G5 A2],
))

#tab([Requisitos do reenquadramento], tabela(colunas: larg, ..cab,
  [#box[REQ-F3-REFR-001]], [Escolher 9:16, 4:5, 1:1 ou 16:9, uma vez por pipeline.], [Outro formato, ou uma segunda ferramenta igual, são recusados ao guardar.], [PL3-G1 RESIZE-003, 007; semelhante a PL3-G7 CROP-003],
  [#box[REQ-F3-REFR-002]], [Usar a maior área possível, sem ampliar nem deformar.], [1920×1080 em 9:16 dá 606×1080; as dimensões são pares.], [RESIZE-005, 017],
  [#box[REQ-F3-REFR-003]], [Seguir o rosto principal, juntando outros quando cabem.], [Com o rosto a atravessar a imagem, ele fica na zona central do corte.], [Novo (Q1)],
  [#box[REQ-F3-REFR-004]], [Mover a câmara com suavidade.], [Parada se o rosto só treme; sem saltos dentro de um plano; salto imediato quando o plano muda.], [Novo; no PL3-G7 (CROP-002) o movimento é marcado à mão],
  [#box[REQ-F3-REFR-005]], [Cortar ao centro quando não há rostos.], [Resultado centrado e, em vídeo, com aviso.], [RESIZE-017],
  [#box[REQ-F3-REFR-006]], [Não alterar um vídeo que já tem a proporção.], [Aviso mostrado e operação devolvida.], [Novo],
  [#box[REQ-F3-REFR-007]], [Respeitar a sua posição no pipeline.], [Uma borda posta depois fica inteira; rodar, recortar ou redimensionar antes é tido em conta.], [Novo],
  [#box[REQ-F3-REFR-008]], [Aplicar-se também a imagens.], [Mantém o rosto, a transparência e a orientação EXIF.], [Novo],
  [#box[REQ-F3-REFR-009] \ (não funcional, S)], [Tempo limitado face à duração.], [≤ 3× a duração, a 720p, só com CPU.], [Novo],
))

#tab([Requisitos comuns da plataforma de vídeo], tabela(colunas: larg, ..cab,
  [#box[REQ-F3-PLAT-001] \ (não funcional)], [Uma edição rápida não espera por trabalho pesado.], [Durante uma transcrição, começa em menos de 5 s.], [Novo],
  [#box[REQ-F3-PLAT-002]], [Cancelar pára o trabalho e devolve as operações, uma única vez.], [O worker fica livre em menos de 8 s e a quota é reposta.], [PL2-G5 FA6; PL2-G6 UC-VID-003/FA3],
  [#box[REQ-F3-PLAT-003]], [Uma falha não estraga o lote.], [O vídeo que falha é devolvido e os outros são entregues.], [PL2-G5 Exceções 6 e 7],
  [#box[REQ-F3-PLAT-004] \ (não funcional)], [Limitar tempo e memória.], [Um vídeo que exceda os limites dá erro, e o worker continua a trabalhar.], [PL2-G6 UC-VID-003, exceção 5],
  [#box[REQ-F3-PLAT-005] \ (não funcional)], [Recuperar da morte de um worker.], [Nova entrega até 3 tentativas; depois, erro e devolução.], [Novo],
  [#box[REQ-F3-PLAT-006]], [Dar prioridade ao _premium_ sem bloquear o _free_.], [Numa fila ocupada, o vídeo _premium_ passa à frente.], [PL2-G6 FA1],
  [#box[REQ-F3-PLAT-007] \ (não funcional)], [Sobreviver ao reinício do RabbitMQ.], [Depois do reinício, o processamento continua.], [Novo],
  [#box[REQ-F3-PLAT-008] \ (não funcional)], [Não regredir a base.], [Os testes que já existiam continuam a passar.], [Diretrizes],
))

== Requisitos de origem não integrados

#tab-junta([Requisitos deixados de fora e motivo], tabela(colunas: (1.4fr, 3fr),
  [Requisito de origem], [Motivo],
  [PL2-G6 SIL-006, 009 a 014, 016, 020 (revisão manual)], [Pede um estado intermédio por vídeo e uma interação no meio do processamento, que o modelo do PictuRAS (pipeline do projeto aplicado em lote) não tem. A pré-visualização cobre parte da necessidade.],
  [PL2-G5 BLUR-014 (descartar o resultado)], [Sem deteções, a operação é devolvida, pelo que a decisão deixa de ter custo.],
  [PL2-G6 BLUR-022 (taxa de deteção ≥ 90 %)], [Continua a ser um objetivo válido, mas exige um conjunto de vídeos anotados que não existe. Não é afirmado como cumprido.],
  [PL3-G7 CROP-001, 002, 009 e 010 (posições marcadas à mão)], [Exigem uma edição própria de cada vídeo, e a ferramenta pertence ao projeto inteiro. Seriam um complemento útil quando o seguimento falha.],
  [PL3-G1 RESIZE-004, 006, 009 a 013, 016 (resoluções, dimensões livres e barras)], [Dependem da exportação de uma timeline. A dimensão final obtém-se com a ferramenta _Resize_ da base. As barras não resolvem o problema escolhido.],
))
