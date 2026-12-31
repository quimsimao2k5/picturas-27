// =============================================================================
//  PictuRAS · RAS 2026/2027 · Relatório individual da Fase 3
//  Sobre o template Typst da UC para a Fase 2 (template.typ, cover.typ e fonts/).
//  Compilar:  typst compile --font-path fonts main.typ doc-integracao.pdf
// =============================================================================
#import "cover.typ": cover
#import "componentes.typ": *

#show: project
#set document(title: "PictuRAS — Fase 3: Integração de Novas Funcionalidades", author: "Joaquim Cunha")
#show figure.where(kind: table): it => {
  show figure.caption: c => block(sticky: true, c)
  it
}
#show figure.where(kind: image): set block(breakable: false)
#show raw.where(block: true): it => block(width: 100%, fill: base, inset: 8pt, radius: 2pt, it)

#cover(
  title: "Fase 3 — Integração de Novas Funcionalidades",
  subtitle: "Remover silêncios, anonimizar e reenquadrar",
  group: "Trabalho individual",
  authors: ((name: "Joaquim Cunha", number: "pg63986"),),
  versions: [
    *Commit de partida:* `0523102` (`picturas-um/picturas-27`) \
    *Versão entregue:* _tag_ `Fase3-pg63986` (_branch_ `fase-3`)
  ],
  "Dezembro, 2026",
)

// --- Elementos iniciais (numeração romana) -----------------------------------
#set page(numbering: "i", number-align: center)
#counter(page).update(1)

#include "capitulos/00-historico-versoes.typ"

#outline(title: [Índice], indent: auto, depth: 2)
#outline(title: [Lista de Figuras], target: figure.where(kind: image))
#[
  #quebra-capitulo.update(false)
  #outline(title: [Lista de Tabelas], target: figure.where(kind: table))
  #quebra-capitulo.update(true)
]

// --- Corpo do relatório -------------------------------------------------------
#pagebreak(weak: true)
#set page(numbering: "1", number-align: center)
#counter(page).update(1)

#include "capitulos/01-introducao.typ"
#include "capitulos/02-funcionalidades.typ"
#include "capitulos/03-requisitos.typ"
#include "capitulos/04-arquitetura.typ"
#include "capitulos/05-producao.typ"
#include "capitulos/06-agentes-ia.typ"
#include "capitulos/07-testes.typ"
#include "capitulos/08-conclusao.typ"

// Anexos
#include "capitulos/99-anexos.typ"
