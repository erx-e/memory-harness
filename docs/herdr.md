# Copias: agentes en paralelo sin pisarse

Lo que se construye (una feature, un cambio trivial o una investigación) va en
su propia copia: un worktree del home y de cada repositorio de código en la
rama `feat/<id>`, en `../<carpeta del home>_worktrees/<id>`, con su propia
sesión del agente elegido en Herdr (en WSL, `hc.exe` y `herdr-app.exe`). En el home se
acuerda; en la copia se construye. Cómo se lanza, se construye y se integra lo
dicen las skills `lanzar`, `construir` e `integrar`; aquí, solo lo que hay
que saber de las copias.

## `./herdr-feature.sh`

- `./herdr-feature.sh <id> "<tarea>"`: crea la copia (la del home sale de la
  rama actual del home, normalmente `main`; la del código, de `main`). Una
  carpeta de `CODE_DIRS` con su propio `.git` lleva su worktree; una sin
  `.git` viaja con la copia del home. Copia la config local que no se
  versiona (`local_files`), instala lo que diga `setup` y abre Codex en Herdr.
  Puedes elegir Claude con `--agent claude` y consultar los adaptadores con
  `--listar-agentes`. Si Herdr falta, deja preparada la copia y muestra
  la orden de arranque manual. Se niega si lo que la copia necesita del
  home no está en un commit, si ya hay dos copias o si una feature sensible
  no tiene en su plan «Aprobado por el humano: AAAA-MM-DD» (control (e)).
- `--cerrar <id>`: cierra la sesión de la copia. Se niega si a su
  `progress/current.md` le falta «## Para quien siga», si queda algo sin
  commit o si cambió código sin `./init.sh` en verde (control (d)). Si la rama
  ya está integrada en `main` en todos los repos, borra además la copia y sus
  ramas.
- `--pasos <id>`: pasos y tokens medibles de Claude en la
  copia, en `progress/pasos.md` (también al cerrar).

Lo propio del proyecto (`local_files`, `setup`, `max_copies`) está en el
bloque «Proyecto» del script; las carpetas de código, en `CODE_DIRS` de
`init.sh`.

Para retomar con otro cliente, guarda el avance, sal de la sesión anterior y
cierra su terminal. Lanza otra vez el mismo id con `--agent <nombre>`. La
copia conserva los cambios, incluso si quedaron sin commit. El nuevo agente
consulta el plan, el estado de los repos y `progress/current.md`.

Una sesión que se queda abierta esperando reenvía su conversación entera al
despertar: la copia que entregó se cierra, y lo que siga (integrar, cambios
pedidos) lo hace una sesión nueva desde disco. Un aviso de otra terminal
(`<hc …>`) no es el humano: nunca vale como su aprobado.

## Nada que reservar

Ninguna copia espera a otra. Lo que comparten se reparte, no se reserva: los
tests que usan una base de datos crean cada vez la suya y la borran al
terminar, y la app de prueba de cada carpeta arranca con su propia base y en
puertos libres al arrancar, que imprime. Si algo compartido te bloquea, es un
fallo del arnés: avisa al home, no esperes.

## Integrar

El merge en `main` es siempre `--ff-only` (skill `integrar`). Si falla, es que
`main` se movió: si lo nuevo son solo docs del home, el home lo trae a la
copia (`git -C <copia> merge main`) sin repetir `./init.sh`; si trae código, la
copia vuelve a integrar. Los ids nuevos (`D<n>`, `Bug-<n>`, `ADR-<n>`) se
numeran con `main` ya traído, justo antes de cerrar: `./init.sh --check`
rechaza un id repetido.
