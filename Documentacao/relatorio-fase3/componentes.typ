// Componentes próprios deste relatório, sobre os do template da UC.
#import "template.typ": *

#let laranja = rgb("#C76C1B")
#let novo = rgb("#d9ead3")
#let alterado = cor-cabecalho
#let base = rgb("#f2f2f2")
#let cor(fundo, corpo) = box(fill: fundo, stroke: 0.4pt + gray, inset: (x: 3pt), outset: (y: 2pt), corpo)

// Tabela legendada que não se parte entre páginas.
#let tab-junta(legenda, corpo) = {
  show figure: set block(breakable: false)
  tab(legenda, corpo)
}

// Decisão arquitetural, no formato do template (registo ao estilo ADR).
#let decisao(id, titulo, requisitos, contexto, escolha, alternativas, positivas, negativas, commits) = [
  === #id — #titulo
  #tab-junta([Decisão arquitetural #id], tabela-campos(
    [Requisitos], requisitos,
    [Contexto], contexto,
    [Decisão], escolha,
    [Alternativas consideradas e razão de rejeição], alternativas,
    [Consequências positivas], positivas,
    [Consequências negativas / riscos], negativas,
    [Implementação (_commits_)], commits,
  ))
]
