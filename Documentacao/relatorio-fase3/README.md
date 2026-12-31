# Relatório da Fase 3

Fonte em [Typst](https://typst.app) do `doc-integracao.pdf`, sobre o template da UC para a Fase 2. Para gerar o PDF
(precisa de rede na primeira vez, por causa dos diagramas):

```bash
typst compile --font-path fonts main.typ doc-integracao.pdf
# ou, sem o programa typst:  pip install typst
python -c "import typst; typst.compile('main.typ', output='doc-integracao.pdf', font_paths=['fonts'])"
```

- `main.typ`: capa, índices e ordem dos capítulos; `capitulos/`: um ficheiro por capítulo.
- `template.typ`, `cover.typ`, `fonts/`: template da UC; `componentes.typ`, `diagramas.typ`: acrescentos deste relatório.

Antes de entregar, `grep -rn "preencher\[\|falta\[" main.typ capitulos` não deve devolver nada.
