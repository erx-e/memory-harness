---
name: integrar
description: Integrar en main la copia que el humano aprobó y subirla. Solo la lanza el humano escribiendo /integrar <id>.
disable-model-invocation: true
argument-hint: <id>
---

# Integrar F-$ARGUMENTS

El humano la aprobó al escribir este comando: es su aprobado (control (b)).

1. Comprueba en la copia (`../<carpeta del home>_worktrees/$ARGUMENTS`) que
   `./init.sh --status` dice que la verificación vale.
2. Pide a la copia «integra $ARGUMENTS» (skill `construir` › Integrar) y espera
   su aviso: trae `main`, verifica y cierra con `./init.sh --close`.
3. En el home, en cada repo con cambios: `git merge --ff-only feat/$ARGUMENTS`
   y el push (los dos piden confirmación en pantalla).
4. `./herdr-feature.sh --cerrar $ARGUMENTS`: cierra la sesión y borra la copia.
5. Anota en `progress/pasos.md` la fila de la feature (entregada, integrada,
   rondas de cambios). La deuda que quede, como `D<n>` en
   `progress/pending.md`. Si enseñó una trampa del código, un chequeo de
   `lint.sh`; si algo no lo logró el agente, a `docs/lessons.md` › Lo que el
   agente no logró.
6. Lanza la siguiente `ready` que quepa (skill `lanzar`) y, si no queda nada
   abierto, propón `/clear`.
