---
name: lanzar
description: Lanzar en una copia (worktree del home y de cada repositorio de código, con su propia sesión, vía Herdr) una feature ready, un cambio trivial o una investigación acordada, decidiendo qué cabe a la vez. Úsala en el home tras el «sí» del humano y cada vez que una copia termina o se integra.
---

# Lanzar

No le pidas permiso al humano para lanzar lo acordado: díselo al hacerlo.

## Qué cabe a la vez

Compara su línea «Paralelo» con las copias en marcha («Copias» en
`./init.sh --status`):

- Como mucho dos copias (`max_copies` de `herdr-feature.sh`): la máquina es una.
- Solo una con «esquema sí»: dos cambios del esquema de datos a la vez chocan
  al integrar.
- Ninguna que comparta zona con otra en marcha, ni que dependa de algo sin
  integrar en `main`.

Si la siguiente `ready` no cabe, lanza la primera que sí y dilo.

## Cómo

1. Commit en el home de lo que la copia necesita (el plan, el spec, la cola):
   el script se niega si falta.
2. `./herdr-feature.sh <id> "<tarea>"` abre Codex por defecto. Para elegir otro cliente consulta `./herdr-feature.sh --listar-agentes` y usa `--agent <cliente>` antes del id. La tarea dice qué construir y con qué
   skill, por ejemplo: «Construye F-<id> (<name>) según
   specs/<name>/plan.md, con la skill construir». En un cambio
   trivial: qué, dónde y cómo queda. El script crea
   `../<carpeta del home>_worktrees/<id>` con el home y cada repositorio de
   código en `feat/<id>`, instala, te enseña la cuota y abre la sesión en
   Herdr.
3. Dile al humano qué lanzaste y por qué esa.

Si la cuota de Claude de 5 horas pasa del 90 %, no lances más trabajo con Claude: dile cuánto queda y cuándo se
renueva.
