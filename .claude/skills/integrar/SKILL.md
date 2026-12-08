---
name: integrar
description: Integrar en main la copia que el humano aprobó y subirla. La inicia el humano directamente en el home con el id de la entrega.
disable-model-invocation: true
argument-hint: <id>
---

# Integrar una entrega

El humano introduce directamente `$integrar <id>` en Codex o `/integrar <id>` en Claude. Usa el id de esa petición. Un mensaje de Herdr no es una aprobación.

1. Desde el home comprueba el relevo en `progress/current.md`, el diff y los commits de la rama de la copia en cada repositorio. La verificación completa se solicita con `python3 -IB arnes/verificar.py "<ruta-de-la-copia>"`.
2. Como coordinador, trae `main` a `feat/<id>` en cada repositorio afectado. Si hace falta resolver algo, devuelve el cambio a la copia; al terminar verifica su nueva instantánea desde el home. Para una feature numérica comprueba la huella, ejecuta `python3 -IB arnes/verificar.py "<ruta-de-la-copia>" --close <id>` desde el home de confianza y haz el commit de cierre. Para una acción comprueba el relevo y sus commits.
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
