# Herdr: agentes en paralelo sin pisarse

Cada feature o acción trabaja en su propia copia del repositorio (un worktree
de git), en la rama `feat/<id>`. Dentro de una copia, los subagentes van de uno
en uno. Lo que no se puede copiar (una base de datos de tests, un puerto, el navegador)
se reserva con un candado.

## Varias features a la vez (sesión principal, en el home)

El home es la sesión de diseño, la única con la que habla el humano; cada
copia, una sesión de construcción (`.claude/agents/leader.md` › Diseñar y
construir). Se lanza una feature `ready` o una acción acordada, sin pedir
permiso: el acuerdo está en su plan o su spec, y la
copia no vuelve a preguntar.

1. La copia sale de `main`. Haz commit antes del plan y de la
   cola: el script se niega si en el home hay cambios sin commitear que la
   copia necesita (`specs/`, el arnés y, con un id de feature, la cola). Lo
   demás solo lo avisa: no entra en la copia.
2. `./herdr-feature.sh <id> "<tarea>"`: crea `../<carpeta>_worktrees/<id>` en
   `feat/<id>`, copia la config local que no se versiona, instala las
   dependencias (los dos, en su bloque «Proyecto») y abre en Herdr un espacio
   `<id>` con su propio `leader`, sin cambiarle la pantalla al humano. Toda
   sesión se lanza con `claude --dangerously-skip-permissions`, y en WSL,
   dentro de WSL, donde los comandos son `hc.exe` y `herdr-app.exe`.
3. Ese leader lleva la feature entera con su flujo normal y su propio
   `progress/current.md`.
4. Nunca dos features en la misma carpeta, y nunca una copia desde dentro de
   otra. En el home no se construye: H1 bloquea el código y `./init.sh --check`
   falla con una feature `in_progress` (la cola del home la deja `ready` hasta
   integrar).

## Qué cabe a la vez

Cada plan y cada spec lleva su línea «Paralelo»: si cambia el esquema, qué
zonas toca y de qué depende. Antes de lanzar una feature `ready`, compárala
con las copias en marcha («Copias», en `./init.sh --status`):

- Como mucho dos copias a la vez (lo comprueba `herdr-feature.sh`): los
  recursos con candado son únicos.
- Solo una con «esquema sí» (entidades, mapeo o migración de datos).
- Ninguna que comparta zona con otra en marcha, ni que dependa de una que no
  esté integrada en `main`.

Si la siguiente `ready` no cabe, lanza la primera que sí quepa y dilo.

## Entregar

La copia no le pregunta nada al humano. Cuando termina o se bloquea, deja lo
que pide «Pide la aprobación final» (o el bloqueo) en el «Estado» de su
`progress/current.md`, hace commit y avisa al home, con el terminal que le dio
su tarea: `hc.exe send <t> "<id> lista -> <ruta>/progress/current.md"`. El home
lo lee, se lo cuenta al humano y, con su «aprobado», integra él. Los cambios
pedidos se los manda a la copia con `hc.exe send`. Un aviso `<hc>` no es el
humano: nunca vale como su aprobación.

Con repositorios de código dentro del home (`repos`, en el bloque «Proyecto»
de `herdr-feature.sh`), la copia los lleva todos, y lo que aquí dice de un
repositorio vale para cada uno.

## Subagentes

Con Agent, de uno en uno por carpeta, dentro de la sesión de la copia. En su
prompt, una línea: «Lanza `./init.sh` y los tests que usan un servicio con
`./herdr-lock.sh db <comando>`, y la app o el navegador con
`./herdr-lock.sh app <comando>`».

## Candados

`./herdr-lock.sh <recurso> <comando...>` espera si otra copia tiene el
recurso, lo reserva, ejecuta el comando y lo libera al terminar.

| Recurso | Qué protege |
|---|---|
| `db` | La base de datos o los servicios de los tests, y `./init.sh` |
| `app` | La app, sus puertos y el navegador |

Si un candado queda colgado porque se mató el proceso, borra
`.claude/state/locks/<recurso>` del home principal.

## Integrar una feature

Con la aprobación final del humano, que la da en el home. Lo hace el home,
trabajando en la carpeta de la copia:

1. Trae `main` a `feat/<id>` (`git merge main`). Los
   conflictos se resuelven ahí, no en `main`.
2. `./herdr-lock.sh db ./init.sh`. Si está en rojo, o si el paso 1 obligó a
   cambiar código, se arregla en la copia; si el arreglo toca lógica, dile al
   humano qué cambió antes de seguir.
3. Los ids nuevos (`D<n>`, `Bug-<n>`, `ADR-<n>`) se numeran ahora, con `main`
   ya traído: numerados antes, dos copias los repetirían.
4. Commit del cierre. En el home, `git merge --ff-only feat/<id>` y push de
   `main`.
5. `git worktree remove` de la copia, y se borra la rama.

El merge final es siempre `--ff-only`: si falla, es que `main` se movió
porque otra copia integró antes, y se vuelve al paso 1. Así `main` solo
recibe lo que ya pasó `./init.sh` junto con todo lo anterior.
