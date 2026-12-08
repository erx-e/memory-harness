# AGENTS.md — Producto, mapa y reglas comunes

> Lo cargan la sesión principal y cada subagente. Lo de un solo rol está en
> su definición (`.claude/agents/<rol>.md`); los procedimientos, en las skills
> (`.claude/skills/<nombre>/`). El coordinador consulta `.claude/agents/leader.md`.
> Un agente delegado lee el cuerpo de su rol. El cliente que abre la sesión
> adapta estos mismos roles y las skills a su formato.

## El producto

> Para qué existe el proyecto, qué es lo primero que se entrega y qué no se
> hace. Solo cambia cuando cambia el rumbo o un límite, y no copia lo que vive
> en los documentos del mapa.

<!-- Hueco del proyecto. Lo rellena el leader preguntando al humano antes de
la primera feature (docs/project-setup.md): el porqué y los límites no se
deducen del código. Al rellenarlo se quita este comentario. -->

<Qué es el proyecto, para quién y qué problema le resuelve, en dos o tres
frases.>

### Hacia dónde va

<Opcional: la visión, la misión y el orden de lo que viene después de lo
primero, con la fecha en que se decidió.>

### Quién lo usa

- **<Quién.>** <En qué situación lo usa, qué necesita y qué sabe o no sabe
  hacer.>

### Lo primero que se entrega

Está listo cuando:

- <Un resultado que el humano puede comprobar, no una lista de features.>

Entra: <las features o los bloques, por su id (F-<id>)>. Todo lo demás de la
cola va después.

### Qué NO hace

- **<Lo que queda fuera.>** <Por qué, y qué tendría que pasar para
  reconsiderarlo.>
- **Nada que no esté en lo primero que se entrega, antes de entregarlo.** Lo
  que aparezca por el camino va a la cola o a `progress/pending.md`.

### Qué es sensible

<Lo que, si sale mal, cuesta dinero, datos personales o la confianza del
usuario: por ejemplo, los cobros, los datos personales, los permisos y las
credenciales.> Su plan o su spec espera el aprobado del humano y, al
construirlo, lleva reviewer (control (e)). Sus rutas van en `SENSIBLES`, al
principio de `init.sh`.

## Mapa

Este es el home del proyecto: guarda el arnés y los docs, y aquí se abren las
sesiones. El código vive en las carpetas de `CODE_DIRS`, al principio de
`init.sh` (la única lista de carpetas de código). Una carpeta con su propio
`.git` es un repositorio aparte, que el git del home ignora; una sin `.git`
es parte de este. Los comandos de git sobre un repositorio de código llevan
`-C <carpeta>`.

Antes de cambiar una carpeta de código, abre su `AGENTS.md` y las skills
locales que corresponden al encargo. Cada repositorio hijo mantiene sus
instrucciones junto al código. Para un cambio transversal se consultan las
guías de todos los repos afectados. El mapa, el plan y los acuerdos comunes
viven en el home. El alta de repositorios, skills y agentes está en
[Preparar el proyecto](docs/project-setup.md) y [El arnés](docs/arnes.md).

| Archivo | Qué es |
|---|---|
| `feature_list.json` | La cola de features. Cuando crece, se lee y se edita por su entrada (`"id": <n>,`), nunca entera |
| `progress/current.md` | La feature en construcción de esta carpeta y su avance |
| `progress/pending.md` | Preguntas al humano (`Q<n>`) y deuda (`D<n>`). Se busca con grep |
| `progress/pasos.md` | Lo que costó cada feature (tokens releídos) y cómo salió |
| `specs/<name>/plan.md`, `spec.md` | Lo acordado de una feature: decisiones, plan, diseño y, si es `large`, su spec |
| `progress/<rol>_<name>.md` | Informes del implementer, el adversary, el ui_reviewer y el reviewer |
| `docs/architecture.md`, `docs/conventions.md` | Las reglas del código |
| `docs/verification.md` | Qué se verifica y las trampas del entorno |
| `docs/lessons.md` | Trampas, callejones sin salida, lo que el agente no logró y decisiones que no se reabren |
| `docs/project-setup.md` | Preparar el proyecto, una sola vez |
| `docs/herdr.md`, `docs/ui-review.md`, `docs/graphify.md` | Guías puntuales: las copias, mirar una pantalla y el grafo del código |
| `init.sh`, `lint.sh` | `./init.sh`: verificación completa, con las carpetas de código a la vez y sin repetir la que no cambió desde su última en verde; `--todo`: sin saltar nada; `--status`: el estado; `--check`: solo validaciones; `--close <id>`: cierra la feature |
| `herdr-feature.sh`, `arnes/agentes/` | Registro de clientes y lanzamiento de cada copia en Herdr |

## Los cinco controles duros

Es lo único que el arnés impone. Todo lo demás de este repositorio es guía:
aplícala con criterio, y si no encaja con lo que tienes delante, dilo.

| Control | Qué lo impone |
|---|---|
| (a) Los secretos no se leen | Permisos del cliente elegido (guía de Codex en `docs/permisos-codex.md`, configuración de Claude en `.claude/settings.json`) |
| (b) El push y la integración en `main`, solo con el aprobado del humano | Aprobación directa del humano en el home al invocar la skill `integrar`; permisos efectivos del cliente |
| (c) En el home no se escribe código; una copia no hace push | Perfil del coordinador y hooks compartidos del arnés |
| (d) Nada se entrega sin `./init.sh` en verde | La huella de `./init.sh` (`.claude/state/`, que solo escriben los scripts); `--close` y `herdr-feature.sh --cerrar` se niegan sin ella |
| (e) Lo sensible (El producto › Qué es sensible) espera el aprobado del humano | `herdr-feature.sh` no lanza un plan «Sensible: sí» sin su línea «Aprobado por el humano»; `--close` exige el `APPROVED` del reviewer si el cambio toca rutas sensibles (`SENSIBLES`, en `init.sh`) |

Las copias de Herdr editan y prueban dentro de su sandbox. El coordinador
revisa el diff, verifica la instantánea y guarda los commits en la rama de
cada copia. Los recursos privados del host y el Git real están fuera de las
herramientas de la copia. Lo sensible exige el aprobado del plan en el home.
Si la tarea sale del alcance aprobado, la copia detiene esa operación y el home
pide una decisión directa al humano. Si un control te frena, corrige la causa
o para y dilo. [Permisos y entrega](docs/permisos-codex.md) · [Hooks](docs/hooks.md)

## Cómo se trabaja

- **Una feature en construcción por carpeta.** En el home se acuerda; en una
  copia se construye. Solo el leader cambia el `status` de una feature.
- **Nunca se espera a otra sesión.** Si algo compartido te bloquea (la base,
  un puerto, un archivo), es un fallo del arnés: se avisa, no se espera.
- **El humano decide** qué se construye, aprueba lo sensible y aprueba el
  resultado, viendo las pruebas, no el diff.
- **Verificación proporcional** (`docs/verification.md`): un test por regla y
  su borde; `./init.sh` completo una vez, al final, desde el coordinador sobre la copia;
  `./init.sh --status` dice si sigue valiendo. Una pantalla nueva o cambiada
  la mira el `ui_reviewer`, no quien la hizo.
- **Git:** el coordinador hace el commit en la rama de la copia tras revisar el diff. Integrar en `main` y el push, solo
  con su aprobado.
- **Repositorio limpio:** sin temporales ni salidas de debug; cada TODO cita
  `F-<id>`, `D<n>` o `Q<n>` (lo comprueba `lint.sh`).
- **Herramientas abiertas.** Abre la skill desde el catálogo del cliente o por su
  `SKILL.md`. En Claude se usa `Skill`; en Codex, `$nombre`. Agrupa las
  operaciones independientes cuando el cliente lo permita.
- **Ante un tropiezo con el arnés,** primero se quita una restricción; una
  regla nueva entra solo si sustituye a otra.
- **Cita las features como `F-<id>`** (`F-12`, o `F-12 (export_csv)`).
- **Para orientarte,** grep y lectura directa; el grafo (`graphify query`)
  para preguntas amplias.
