#import "../componentes.typ": *

= Introdução

== Propósito e âmbito

Este relatório descreve a integração de três funcionalidades da Fase 1 no repositório oficial do PictuRAS:

+ *Remover silêncios* de vídeos falados, com origem no PL2-G6;
+ *Anonimizar rostos e matrículas* em imagens e vídeos, com origem no PL2-G5 e no PL2-G6;
+ *Reenquadrar seguindo o sujeito*, em imagens e vídeos, com origem no PL3-G1.

As duas últimas são demoradas quando comparadas com um ajuste de brilho, e a primeira muda a duração do vídeo. Integrá-las sobre o único worker de vídeo da base agravaria falhas que já lá estavam, como uma edição rápida ficar presa atrás de uma legendagem, ou um cancelamento que não parava o trabalho nem devolvia a quota. Por isso, a integração inclui também uma camada comum de robustez: três filas de vídeo, processos supervisionados, devolução de operações, limites, novas tentativas e prioridade premium.

== _Baseline_ e repositório

#tab-junta([Artefactos de partida], tabela(colunas: (5cm, 1fr),
  [Artefacto], [Versão / referência],
  [Repositório de partida], [`picturas-um/picturas-27`, _commit_ `0523102`],
  [Repositório entregue], [`quimsimao2k5/picturas-27`, _tag_ `Fase3-pg63986` (_branch_ `fase-3`)],
  [Diretrizes da Fase 3], [Versão 2, de 21 de dezembro de 2026],
  [Requisitos de origem], [`doc-ext-requisitos.pdf` do PL2-G5, do PL2-G6, do PL3-G1 e do PL3-G7],
))

Não foi usado código da Fase 2 do meu grupo; as medições dessa fase só aparecem como termo de comparação.

== Organização do documento

O documento segue a estrutura recomendada nas diretrizes e centra-se no que mudou. O que já está documentado é referido: a utilização no `README.md`, as regras para quem mantém o sistema no `AGENTS.md` e as especificações completas nos relatórios da Fase 1. Os identificadores ligam os capítulos: os requisitos (`REQ-F3`, capítulo 3) justificam as decisões (`DA`, capítulo 4), e os dois são ligados aos testes (`TST`) na matriz do capítulo 7.
