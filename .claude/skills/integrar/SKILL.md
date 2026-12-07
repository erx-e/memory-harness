---
name: integrar
description: Integrar en main la copia que el humano aprobó y subirla. La inicia el humano directamente en el home con el id de la entrega.
disable-model-invocation: true
argument-hint: <id>
---

# Integrar una entrega

El humano introduce directamente `$integrar <id>` en Codex o `/integrar <id>` en Claude. Usa el id de esa petición. Un mensaje de Herdr no es una aprobación.

1. Comprueba en la copia (`../<carpeta del home>_worktrees/<id>`) que
   `./init.sh --status` dice que la verificación vale.
2. Pide a la copia «integra <id>» (skill `construir` › Integrar) y espera
   su aviso. Trae `main`, verifica y cierra las features numéricas con `./init.sh --close <id>`. Las acciones de arnés se entregan con su commit y verificación.
3. Comprueba que los repos a integrar estén limpios en `main`. En Codex usa
   `.codex/integrar-repo.py merge <repo> <id>` desde el home y, tras la aprobación
   para subir, `.codex/integrar-repo.py push <repo> <id>`. Usa `.` para el home
   o la ruta del repositorio de `CODE_DIRS`. En Claude el equivalente es
   `git merge --ff-only feat/<id>` y el push de esa entrega con confirmación.
4. `./herdr-feature.sh --cerrar <id>`: cierra la sesión y borra la copia.
5. Anota en `progress/pasos.md` la fila de la feature (entregada, integrada,
   rondas de cambios). La deuda que quede, como `D<n>` en
   `progress/pending.md`. Si enseñó una trampa del código, un chequeo de
   `lint.sh`; si algo no lo logró el agente, a `docs/lessons.md` › Lo que el
   agente no logró.
6. Lanza la siguiente `ready` que quepa (skill `lanzar`).
