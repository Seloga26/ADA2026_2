# Informe

Fuente LaTeX del informe técnico. Cada sección vive en `secciones/` y tiene un responsable.

## Compilar

Desde esta carpeta:

```
latexmk main.tex
```

El PDF queda en `build/main.pdf`, que no se versiona. La copia entregada se guarda como
`informe_entrega_final.pdf`; la de la primera entrega es `informe_primera_entrega.pdf`. Las
diapositivas de la sustentación se compilan igual con `latexmk sustentacion.tex`.

## Reglas

- Cada integrante edita solo sus secciones; `main.tex` y `preambulo.tex` cambian en PR dedicados.
- Las figuras se generan con los scripts y se toman de `resultados/`.
- Las referencias van en `referencias.bib`.
- El PDF final se versiona solo en la entrega.
