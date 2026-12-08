# Harness Engineering para agentes de código

Plantilla para que agentes de IA construyan software de forma **autónoma y
verificable** con Codex, Claude Code u otro cliente registrado.
Es un **arnés**: el conjunto de instrucciones, scripts y comprobaciones que
rodea a los agentes para que trabajen solos sin perderse, sin saltarse pasos
y sin gastar de más.

La plantilla no trae aplicación ni ejemplo: trae el arnés vacío de proyecto,
listo para envolver tu código. Se apoya en cuatro ideas:

- **Hablas con una sola sesión y decides dos veces.** Le dices qué quieres, te
  lo devuelve con sus palabras y pregunta hasta que estén de acuerdo. Con tu «sí»
  lanza ella el trabajo, y solo vuelve a ti con el resultado, para que lo
  pruebes y lo apruebes.
- **Cinco controles duros y lo demás es guía.** Solo cinco cosas se imponen
  con hooks y permisos: los secretos, el push, dónde se escribe el código, la
  verificación y lo sensible. Todo lo demás son instrucciones cortas que el
  agente aplica con criterio.
- **Cada cosa se construye en su copia.** Una feature va en una copia aislada
  del proyecto, con su propia sesión: varias avanzan a la vez sin pisarse.
- **Menos es más.** Ante un tropiezo con el arnés, primero se quita una
  restricción; una regla nueva entra solo si sustituye a otra.

## Índice

1. [Qué es y qué problema resuelve](#qué-es-y-qué-problema-resuelve)
2. [Requisitos](#requisitos)
3. [Los cinco controles](#los-cinco-controles)
4. [El home y las copias](#el-home-y-las-copias)
5. [La vida de una feature](#la-vida-de-una-feature)
6. [El árbitro: init.sh](#el-árbitro-initsh)
7. [Cómo empezar un proyecto](#cómo-empezar-un-proyecto)
8. [Estructura del repositorio](#estructura-del-repositorio)
9. [Créditos y licencia](#créditos-y-licencia)

## Qué es y qué problema resuelve

Un agente de IA que trabaja solo en un proyecto tropieza siempre con lo mismo:

- **Olvida.** Cada sesión y cada subagente empiezan de cero.
- **Supone.** Si una regla no está escrita, la inventa con lo que tenga a
  mano.
- **Se aprueba a sí mismo.** Dice «funciona» sin demostrarlo.
- **Interrumpe o hace de más.** Pide permiso a cada paso, o da el máximo
  aunque el cambio sea pequeño: specs largos, baterías de tests, entornos
  levantados.

La respuesta del arnés es una idea: **el repositorio es el sistema**. Lo que
importa vive en archivos versionados (el producto, las reglas del código, la
cola de trabajo, lo decidido), y un script comprueba lo que se puede
comprobar sin juicio. Así nada depende de lo que recuerde el modelo.

Unas palabras que se usan en el resto:

- **Feature:** una unidad de trabajo de la cola (`feature_list.json`): una
  pantalla, un comando, una regla que cambia. Se cita como `F-<id>`.
- **Tamaño:** cuánto cambia una feature: `small`, `medium` o `large`. Decide
  quién la diseña y quién la implementa. Un cambio **trivial** (un texto, un
  estilo, un renombre) no llega a feature.
- **Plan y spec:** lo acordado de una feature, escrito antes de construirla,
  en `specs/<name>/plan.md`; si es `large`, además su especificación,
  `spec.md`.
- **Subagente:** un agente que la sesión principal lanza para una tarea
  concreta, con el contexto vacío.
- **Skill:** un procedimiento escrito que el agente carga solo cuando hace
  falta (por ejemplo, cómo acordar una feature contigo).
- **Hook:** un comando que Claude Code ejecuta por su cuenta antes o después
  de una acción, y que puede bloquearla.
- **Home y copia:** la carpeta del proyecto donde hablas con el agente, y la
  copia aislada donde se construye cada cosa (abajo).

## Requisitos

| Herramienta | ¿Hace falta? | Para qué |
|---|---|---|
| Codex CLI o [Claude Code](https://github.com/anthropics/claude-code) | Uno de los clientes registrados | Codex es el agente predeterminado; cada copia puede elegir otro cliente |
| Python 3.9 o superior | Sí | Lo usan `init.sh` y el hook de los controles, aunque tu proyecto sea de otro lenguaje |
| Bash y `flock` | Sí, para el lanzador | Mantienen un solo escritor por copia. En Windows se puede usar WSL |
| git | Sí | El historial es git, cada copia es un worktree y el reviewer revisa con `git diff` |
| Herdr (`herdr-app` y `hc`) | Recomendado | Abre la sesión de cada copia y lleva los avisos entre sesiones. Sin él, la copia se crea igual y el lanzador imprime el comando para abrirla |
| [graphify](https://github.com/Graphify-Labs/graphify) | Opcional | Un grafo del código para preguntas amplias. Sin él, los agentes se orientan con grep |
| `playwright-cli` o `chrome-devtools` | Solo con interfaz web | Que un agente mire las pantallas en el navegador, con capturas |

## Los cinco controles

Es lo único que el arnés impone. Si un control frena a un agente, no lo
esquiva: corrige la causa o para y te lo dice.

| Control | Qué significa | Qué lo impone |
|---|---|---|
| (a) Los secretos no se leen | Ningún agente abre un `.env`, una clave privada o un certificado | Perfil de permisos del cliente. [Codex](docs/permisos-codex.md) y [Claude](.claude/settings.json) |
| (b) El push y la integración en `main`, solo con tu aprobado | Lo construido no llega a `main` ni sale a internet sin que tú digas «sí» en pantalla | Permisos del cliente y la invocación directa de la skill `integrar` en el home |
| (c) En el home no se escribe código; una copia no hace push | El home acuerda y la copia construye; solo el home, contigo, integra | Los sandboxes de Codex y Claude y las guardas del arnés |
| (d) Nada se entrega sin `./init.sh` en verde | Una feature no se cierra si su código no pasó la verificación completa | La huella que deja [`init.sh`](init.sh) en `.claude/state/`, que solo escriben los scripts |
| (e) Lo sensible espera tu aprobado | Lo que el proyecto marca como sensible (por ejemplo, el dinero o los datos personales) no se lanza sin tu aprobado del plan y no se cierra sin un revisor que lo apruebe | [`herdr-feature.sh`](herdr-feature.sh) al lanzar; `./init.sh --close` al cerrar, por las rutas que declara el proyecto |

Qué es sensible lo dice cada proyecto en [`AGENTS.md`](AGENTS.md) › El
producto; sus rutas, en la línea `SENSIBLES` al principio de `init.sh`.

Todo lo demás (los tamaños, el adversary, quién revisa qué, cuántos tests) es
guía: está escrito en los agentes y en las skills, y el agente lo aplica con
criterio. Así el arnés no choca con cada cliente nuevo, y adaptarse cuesta poco.

## El home y las copias

El **home** es la carpeta del proyecto: guarda el arnés y los docs, y ahí
abres la sesión con la que hablas. El código vive dentro, en las carpetas que
lista la línea `CODE_DIRS` al principio de `init.sh` (la única lista: los
demás scripts y el hook la leen de ahí). Hay dos formas, y se pueden mezclar:

- **Un repositorio por carpeta.** Cada carpeta de código es un repositorio con
  su propio git, que el git del home ignora. Por ejemplo, `api/` y `web/`,
  cada una con su remoto.
- **Todo en uno.** El código vive en una carpeta del mismo repositorio que el
  arnés (por ejemplo, `src/`), sin git propio.

Cada cosa que se construye va en su **copia**: un worktree de git del home y
de cada repositorio de código, en la rama `feat/<id>`, en la carpeta
`../<home>_worktrees/<id>`, con su propia sesión del cliente elegido. Una carpeta de
código sin git propio viaja dentro de la copia del home. La copia la crea
[`herdr-feature.sh`](herdr-feature.sh), que además:

- se niega si lo que la copia necesita (el plan, la cola) no está en un
  commit, si ya hay dos copias o si una feature sensible no lleva tu aprobado;
- prepara las dependencias públicas declaradas y abre el agente con su perfil aislado de copia;
- al cerrar, registra las métricas disponibles para esa sesión en `progress/pasos.md`.

**Ninguna copia espera a otra.** Lo compartido se reparte, no se reserva: los
tests que usan una base de datos crean la suya, y la app de prueba de cada
copia arranca en sus propios puertos. Si algo compartido bloquea, es un fallo
del arnés, y se avisa.

El coordinador se elige en el home. `./herdr-feature.sh --listar-agentes`
muestra las opciones para copias. Usa `--agent claude` en el lanzamiento para
elegir Claude. La distribución de instrucciones y skills entre home y repos,
el relevo y el contrato para registrar futuros agentes están en
[El arnés](docs/arnes.md) y [Herdr](docs/herdr.md).

## La vida de una feature

```
tú pides  →  acordar  →  tu «sí»  →  lanzar  →  construir en la copia  →  tú pruebas  →  integrar
              (home)                  (home)       (copia, sin preguntarte)                   (home)
```

1. **Pides algo** al leader, la sesión del home: una feature, un cambio
   trivial o una investigación.
2. **Acordar** (skill [`acordar`](.claude/skills/acordar/SKILL.md)). Te lo
   devuelve con sus palabras, averigua solo lo que se puede averiguar y te
   pregunta solo lo que decides tú, numerado y con su recomendación, para que
   puedas responder «sí a todo». Propone el tamaño y si es sensible. Con tu
   «sí» escribe el plan (y el spec, si es `large`) y hace commit. Si es
   sensible, espera además tu «aprobado» al plan.
3. **Lanzar** (skill [`lanzar`](.claude/skills/lanzar/SKILL.md)). Decide qué
   cabe a la vez (como mucho dos copias, que no toquen lo mismo) y crea la
   copia. No te pide permiso: te dice qué lanzó.
4. **Construir** (skill [`construir`](.claude/skills/construir/SKILL.md)), en
   la copia, sin preguntarte nada:
   - **implementa:** una `small`, el propio leader de la copia; una `medium`
     o `large`, el agente `implementer`, con el diseño ya decidido;
   - **intenta romperlo:** todo cambio con lógica pasa por el `adversary`,
     que escribe tests que fallan, sobre todo tests de propiedades (con
     entradas generadas), y no arregla nada;
   - **mira la pantalla:** si cambia una, el `ui_reviewer` la mira en el
     navegador, con capturas y datos inventados;
   - **revisa:** si es `large` o sensible, el `reviewer`, con el contexto
     limpio, y en lo sensible además una revisión de seguridad;
   - **entrega:** deja los archivos y las pruebas locales. Desde el home, el coordinador verifica una instantánea, revisa el diff y hace los commits en la rama de la copia.
5. **Pruebas el resultado.** La entrega te dice, sin abrir archivos, qué
   cambió, cómo se probó, qué no cubren las pruebas, el riesgo y cómo se
   revierte. Pides cambios o invocas la skill `integrar` directamente en el home (`$integrar <id>` en Codex o `/integrar <id>` en Claude).
6. **Integrar** (skill [`integrar`](.claude/skills/integrar/SKILL.md), que
   solo arrancas tú). El coordinador actualiza la rama de la copia, verifica la instantánea final y cierra la feature. En el home hace el merge `--ff-only` y el push con tu aprobación, cierra la copia, anota la deuda que quede y lanza la siguiente.

| Tamaño | Qué cambia | Quién implementa | Qué se escribe antes |
|---|---|---|---|
| trivial | Un texto, un estilo o un renombre, sin lógica. No es una feature | el implementer, en una copia | nada |
| small | Una regla, un tope, un campo o una opción de algo que existe | el leader, en la copia | plan |
| medium | Una pieza nueva con lógica propia | el implementer | plan y diseño |
| large | Un flujo que cruza componentes, una migración o un refactor | el implementer | spec |

Los agentes viven en [`.claude/agents/`](.claude/agents/):

| Agente | Qué hace | Qué no hace |
|---|---|---|
| [`leader`](.claude/agents/leader.md) | La sesión principal: en el home acuerda contigo y lanza; en una copia construye y entrega | Escribir código en el home |
| [`implementer`](.claude/agents/implementer.md) | Implementa una feature entera con sus tests y la verifica | Rediseñar lo acordado, hacer commits |
| [`adversary`](.claude/agents/adversary.md) | Intenta romper el cambio con tests que fallan | Arreglar nada ni tocar el código de producto |
| [`ui_reviewer`](.claude/agents/ui_reviewer.md) | Mira en el navegador la pantalla que cambió | Editar código |
| [`reviewer`](.claude/agents/reviewer.md) | Revisa lo `large` y lo sensible contra su plan y las reglas | Editar código |

Cada uno deja un informe corto en `progress/<rol>_<name>.md` y responde con
una línea que apunta a él. El leader elige el modelo de cada subagente según
su definición; en lo sensible, el adversary y el reviewer van en un modelo
distinto del que escribió el código.

Lo que se aprende por el camino no se pierde: las preguntas abiertas y la
deuda van a [`progress/pending.md`](progress/pending.md) (`Q<n>` y `D<n>`,
con una línea «Revisar cuando» que `init.sh` te recuerda al arrancar), y las
trampas y decisiones que no se reabren, a
[`docs/lessons.md`](docs/lessons.md). Lo que se corrige dos veces en el
código pasa a ser un chequeo de `lint.sh`.

## El árbitro: init.sh

[`init.sh`](init.sh) es la única verificación. Lo que dice manda sobre lo
escrito a mano.

| Orden | Qué hace | Quién la usa |
|---|---|---|
| `./init.sh` | La verificación completa: valida el arnés y, por cada carpeta de código, a la vez, `lint.sh` y los tests. Salta la carpeta que no cambió desde su última verificación en verde | Quien implementa, una vez al final |
| `./init.sh --todo` | Lo mismo, sin saltar nada | Cuando hace falta repetirlo entero |
| `./init.sh --status` | Las validaciones rápidas y el estado real: features, copias, siguiente id libre, deuda que toca revisar y si la última verificación sigue valiendo | El hook de inicio de cada sesión |
| `./init.sh --check` | Solo las validaciones rápidas | Para comprobar el arnés |
| `./init.sh --close <id>` | Cierra la feature tras tu aprobado. Se niega sin la verificación en verde (control (d)) o, si tocó rutas sensibles, sin el `APPROVED` del reviewer (control (e)) | La copia, al integrar |

Con la lista de código vacía, como viene la plantilla, `init.sh` solo valida
el arnés: no ejecuta tests hasta que el proyecto pone los suyos.
[`lint.sh`](lint.sh) trae un chequeo común (cada TODO cita la feature, la
deuda o la decisión que lo resuelve) y un bloque vacío para el análisis
estático del proyecto.

## Cómo empezar un proyecto

El procedimiento entero está en
[`docs/project-setup.md`](docs/project-setup.md), y lo sigue el leader
contigo la primera vez. En resumen:

1. **Copia la plantilla** en la carpeta que será el home (o dentro del
   repositorio que ya tienes) y clona dentro los repositorios de código.
2. **Escribe la lista de código:** `CODE_DIRS=(api web)` al principio de
   `init.sh`, y las carpetas con git propio, en `.gitignore`.
3. **Cuéntale el producto.** El leader rellena `AGENTS.md` › El producto
   preguntándote: para qué existe, quién lo usa, qué es lo primero que se
   entrega, qué no hace y qué es sensible. No lo deduce del código.
4. **Las reglas del código.** Si ya hay código, el leader redacta
   `docs/architecture.md`, `docs/conventions.md` y `docs/verification.md` a
   partir de él y te los enseña; si no, te pregunta qué está decidido.
5. **La verificación.** Los comandos de tests de cada carpeta en `init.sh` y
   el análisis estático en `lint.sh`, en sus bloques «Proyecto».
6. **Lo que el arnés no sabe de tu proyecto:** los secretos propios en el
   `deny` de `.claude/settings.json`, las rutas sensibles en `SENSIBLES`, y
   la carpeta de la web en las skills de diseño.
7. `./init.sh` en verde, una sesión nueva para que cargue todo, y commit.

Después, abre `./codex-home.sh` en el home y dile qué quieres. Para usar Claude como coordinador abre `claude` en esa carpeta. Tu papel es decidir
qué se construye, aprobar lo sensible y aprobar el resultado viendo las
pruebas, no el código.

## Estructura del repositorio

```
CLAUDE.md                  la sesión es el leader; carga AGENTS.md
AGENTS.md                  el producto (lo rellena el proyecto), el mapa, los cinco controles y cómo se trabaja
feature_list.json          la cola de features
init.sh                    la verificación; al principio, el bloque «Proyecto» (CODE_DIRS, SENSIBLES, pruebas)
lint.sh                    el análisis estático (chequeo común y bloque «Proyecto»)
herdr-feature.sh           crear, cerrar y medir copias
codex-home.sh              iniciar Codex en el home o en una copia
arnes/agentes/             un ejecutable por cliente admitido
.agents/skills/            catálogo de skills de Codex
.codex/                    perfiles de Codex y permisos
.claude/
  settings.json            permisos (deny, ask, allow) y hooks (guardas.py y el estado al iniciar)
  hooks/guardas.py         los controles (b), (c) y (d)
  agents/                  leader, implementer, adversary, ui_reviewer y reviewer
  skills/                  acordar, lanzar, construir, integrar, herdr, grilling, in-your-own-words,
                           las de diseño web y las del navegador
docs/
  architecture.md          las reglas del código (esqueleto que rellena el proyecto)
  conventions.md           las convenciones, los tests y la interfaz web (esqueleto)
  verification.md          qué se verifica y las trampas del entorno (esqueleto)
  lessons.md               trampas, callejones sin salida y decisiones que no se reabren
  project-setup.md         preparar el proyecto, una sola vez
  herdr.md                 las copias
  ui-review.md             mirar una pantalla en el navegador
  graphify.md              el grafo del código (opcional)
progress/
  current.md               la feature en construcción de esta carpeta
  pending.md               preguntas (Q<n>) y deuda (D<n>)
  pasos.md                 cuánto costó cada feature y cómo salió
specs/                     lo acordado de cada feature (se crea con la primera)
```

La guía del repositorio web elige las skills de diseño según el encargo.
En Claude, las que declaran `paths` se ofrecen según esos archivos. La tabla de cuál usar para qué está en
[`docs/conventions.md`](docs/conventions.md) › Interfaz web. Las skills del
navegador (`playwright-cli` y `chrome-devtools-cli`) las usa el
`ui_reviewer` siguiendo [`docs/ui-review.md`](docs/ui-review.md).
`grilling` (que te pregunten a fondo sobre un plan) e `in-your-own-words`
(que el agente te devuelva con sus palabras lo que pediste) las puedes
arrancar tú cuando quieras.

## Créditos y licencia

- Plantilla derivada de
  [betta-tech/ejemplo-harness-subagentes](https://github.com/betta-tech/ejemplo-harness-subagentes)
  y, para el flujo con spec, de
  [betta-tech/harness-sdd](https://github.com/betta-tech/harness-sdd).
- La skill `grilling` viene de
  [mattpocock/skills](https://github.com/mattpocock/skills) (MIT, Matt
  Pocock).
- La skill `in-your-own-words` viene de
  [pstack](https://github.com/cursor/plugins/tree/main/pstack) (MIT, Lauren
  Tan). En pstack se inspiran también el agente `adversary`, el principio
  «Fronteras y validación» de `docs/architecture.md` y la regla «Lo que se
  corrige dos veces» del `leader`.
- La skill `chrome-devtools-cli` viene de
  [ChromeDevTools/chrome-devtools-mcp](https://github.com/ChromeDevTools/chrome-devtools-mcp)
  (Apache 2.0, Google LLC).
- La skill `playwright-cli` viene del paquete npm `@playwright/cli` de
  [microsoft/playwright-cli](https://github.com/microsoft/playwright-cli)
  (Apache 2.0, Microsoft Corporation).
- Las 18 skills de movimiento e interacción (`emil-design-eng`, `animate`,
  `choreograph`, `gestures`, `mobile-native`, `break-ui`, `fix-layout-shift`,
  `pick-ui-library`, `review-animations` y las demás) vienen de
  [emilkowalski/skills](https://github.com/emilkowalski/skills) (MIT, Emil
  Kowalski).
- La skill `design-taste-frontend` es taste-skill, de
  [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) (MIT,
  Leonxlnx).
- La skill `impeccable` viene de
  [pbakaus/impeccable](https://github.com/pbakaus/impeccable) (Apache 2.0;
  sus avisos de terceros, en su `NOTICE.md`).
- La skill `frontend-design` viene de
  [anthropics/skills](https://github.com/anthropics/skills) (Apache 2.0).
- La skill `ui-ux-pro-max` viene de
  [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill)
  (MIT, Next Level Builder).
- La skill `modern-web-guidance` viene de
  [GoogleChrome/modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance)
  (Apache 2.0).
- El manual de la skill `herdr` es el que imprimen las órdenes de Herdr
  `hc --skill` y `herdr-app --skill`; se regenera con ellas.

Las carpetas de las demás skills de terceros incluyen su licencia y un
`SOURCE.txt` con su origen. El resto del repositorio se distribuye bajo la
licencia [MIT](LICENSE), con copyright de erx-e.
