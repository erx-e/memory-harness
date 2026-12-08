# Preparar el proyecto

> Lo hace el leader una sola vez por proyecto, con el humano, antes de la
> primera feature. Léelo solo entonces. Al terminar, `./init.sh` en verde y
> un commit en el home.

La plantilla trae el arnés vacío de proyecto: sin código, sin features y con
huecos `<...>` en los docs. `./init.sh` avisa de los huecos mientras haya
features en `pending` y **falla** si una pasa de `pending` con ellos; la marca
`SIN_CONFIGURAR` de `lint.sh` cuenta como un hueco más (paso 5).

## 1. Copiar la plantilla

- **Proyecto nuevo:** copia el contenido de la plantilla, sin su carpeta
  `.git`, en la carpeta que será el home, y ahí `git init -b main`.
- **Proyecto con código:** el home envuelve el código. Copia la plantilla como
  arriba y clona dentro cada repositorio de código, cada uno en su carpeta y
  con su git. Si el humano prefiere el arnés dentro del repositorio que ya
  tiene, copia los archivos del arnés en su raíz sin pisar nada: lo que ya
  existe (`CLAUDE.md`, `.claude/settings.json`, `.gitignore`) se fusiona
  (paso 10).
- Conserva los enlaces simbólicos al copiar. Los scripts se ejecutan: `chmod +x init.sh lint.sh herdr-feature.sh codex-home.sh arnes/agentes/*` si
  la copia perdió el permiso. Los `.sh` van con finales de línea LF
  (`.gitattributes`).
- En `feature_list.json`, `project` y `description`.

## 2. La lista de carpetas de código

Va en una sola línea al principio de `init.sh`: `CODE_DIRS=(api web)`. Es la
única lista: `lint.sh`, `herdr-feature.sh` y `arnes/hooks/politica.py` la
leen de ahí.

- **Una carpeta con su propio `.git`** es un repositorio aparte: la copia de
  una feature le hace su worktree. El git del home la ignora: añade
  `/<carpeta>` a `.gitignore` y, si se usa graphify, `!/<carpeta>` a
  `.graphifyignore`.
- **Una carpeta sin `.git`** es parte del home (el código vive en el mismo
  repositorio que el arnés) y viaja con la copia del home.
- El código va siempre en carpetas, nunca suelto en la raíz: así
  La política compartida distingue el código, que el home no escribe (control (c)),
  del arnés y los docs, que sí.

`./init.sh --check` falla si una carpeta de la lista no existe.

### Instrucciones y skills de cada repositorio

Añade al mapa del home la carpeta, el propósito y el origen de cada repo.
Versiona en cada hijo su `AGENTS.md`, con las instrucciones de su área.
La web puede enlazar su `DESIGN.md`, y la API sus guías de contratos y tests.
Para una skill local, elige un nombre único y conserva con ella sus scripts y
referencias. En un proyecto con un hijo `api/`, una única fuente es
`api/.agents/skills/proyecto-api/SKILL.md`. Añade los enlaces relativos donde
se deba descubrir desde otra sesión:

```bash
mkdir -p api/.claude/skills .agents/skills .claude/skills
ln -s ../../.agents/skills/proyecto-api api/.claude/skills/proyecto-api
ln -s ../../api/.agents/skills/proyecto-api .agents/skills/proyecto-api
ln -s ../../api/.agents/skills/proyecto-api .claude/skills/proyecto-api
```

Aplica la misma distribución a una skill propia de la web. Comprueba el
destino con `test -f .agents/skills/proyecto-api/SKILL.md`. Versiona el
origen en el hijo y los enlaces comunes en el home. Los futuros worktrees
toman la guía del commit del hijo en `main`. Los clientes sin catálogo leen
la ruta de la skill desde el mapa. Para una tarea de los dos repos, abre ambas.

## 3. El producto

`AGENTS.md` › El producto se rellena **preguntando, no deduciendo**: el porqué
y los límites no están en el código. Pregunta al humano lo mínimo, con tu
recomendación cuando la tengas: qué es el proyecto y qué problema resuelve,
quién lo usa, qué es lo primero que se entrega y cuándo está listo, qué no
hace y qué es sensible (lo que toca dinero, datos personales, permisos o
credenciales, y lo propio del proyecto). Escribe sus respuestas sin
adornarlas y quita el comentario del hueco. Lo que prefiera no responder
ahora, como `Q<n>` en `progress/pending.md`.

## 4. Los docs del código

`docs/architecture.md`, `docs/conventions.md` y `docs/verification.md`
quedan sin huecos `<...>`.

- Si el proyecto ya tiene código, redáctalos tú a partir de él, describiendo
  lo que hay y no lo que debería haber, y enséñaselos al humano para que los
  corrija. Si empieza de cero, pregúntale qué está decidido y escribe solo eso.
- Lo que no esté decidido se escribe «Sin decidir todavía (`Q<n>`)» y va como
  `Q<n>` a `progress/pending.md`. Nunca dejes el hueco: el agente que lo lea
  lo rellenará con lo que tenga más cerca.
- En `docs/architecture.md` › Principios, los tres primeros no se omiten: el
  de capas dice qué puede importar a qué (o que hay una sola); el de
  fronteras, por dónde entran los datos de fuera y dónde se validan (o que no
  entran); el tercero se queda tal cual. Lo que el código existente no cumpla,
  como excepción conocida con su `D<n>`.
- Lo que una regla permita comprobar sin juicio (la dirección de imports, el
  formato, los restos de debug) va a `lint.sh` (paso 5), y en el doc queda
  «(lo comprueba `lint.sh`)».
- Las partes marcadas «no se rellena» se quedan como están: rigen en todos
  los proyectos.
- `docs/conventions.md` › Interfaz web: sin interfaz web, se borra la
  sección y, con la confirmación del humano, las skills de diseño de
  `.claude/skills/` (todas las que llevan línea `paths`). Con ella, se
  rellenan sus huecos y lo demás se queda.
- «Commits y pull requests»: lo que diga el humano o, si ya hay historial, lo
  que enseñe `git log`.
- `docs/verification.md` › «Recorrido manual»: cómo se arranca la app, desde
  la raíz del home, y cómo se para. Si dos copias pueden arrancarla a la vez,
  cada una con su propia base y en puertos libres (`docs/herdr.md` › Nada que
  reservar).
- Al rellenar un archivo, quita su nota «Plantilla» y el texto que solo
  explica cómo rellenarlo: los agentes lo leen en cada feature.

## 5. Los bloques «Proyecto» de `init.sh` y `lint.sh`

Acuérdalos con el humano y comprueba cada comando antes de escribirlo.

- **`init.sh`:** `HERRAMIENTAS` (lo que tiene que estar instalado para los
  tests) y `pruebas`, con una rama por carpeta de código: compilar y pasar
  sus tests, cada comando en un `bloque`, en una pasada y sin modo
  vigilante. Si una base de datos de tests es compartida, que cada ejecución
  cree la suya: ninguna copia espera a otra.
- **`lint.sh`:** `reglas`, con una rama por carpeta: el formateador y el
  linter del stack con las reglas de `docs/conventions.md`, y chequeos
  propios solo para lo que ninguna herramienta cubre. Después, borra la línea
  `SIN_CONFIGURAR`. Si el humano decide no tener análisis estático, bórrala
  igual y anota su decisión en ese bloque. Los TODO sin cita ya los comprueba
  el bloque «Común».
- **Tests de propiedades:** la librería del stack (Hypothesis, fast-check,
  CsCheck…), que usan los planes y el adversary, entra como dependencia de
  desarrollo, y `docs/conventions.md` › Tests dice cómo se escribe una
  propiedad, cómo se suben sus iteraciones y cómo se repite un fallo, con
  comandos comprobados. Si el humano la deja para después, como `D<n>`.
- **Permisos:** los comandos de todos los días del stack (`npm test *`, el de
  compilar…) van al `allow` de `.claude/settings.json`, para que no pasen por
  el clasificador ni pregunten.

`./init.sh` tiene que quedar en verde sobre el código que ya existe; lo que
falle se arregla o se anota como `D<n>`.

## 6. Los secretos del proyecto (control (a))

`.claude/settings.json` ya niega leer `.env`, `*.pem`, `*.key`, `*.p12` y
`*.pfx`. Añade al `deny` lo propio del proyecto: las carpetas fuera del
repositorio que guardan credenciales (`Read(~/.<proyecto>/credenciales/**)`),
el almacén de secretos del stack y, si los hay, los comandos que destruyen
datos compartidos. Una regla por carpeta que guarda secretos, no una que lo
niegue todo: las capturas y los datos de prueba también viven fuera.
`.claude/settings.local.json` no se versiona ni viaja a las copias: no guardes
ahí contraseñas.

## 7. Las rutas sensibles (control (e))

`SENSIBLES=(...)`, al principio de `init.sh`: las carpetas del código que
tocan lo que «El producto» › Qué es sensible marca (cobros, datos
personales, migraciones…), desde la raíz del home. Si la rama de una feature
toca alguna, `./init.sh --close` exige el `APPROVED` del reviewer. Vacía,
`--close` no lo exige nunca; el plan «Sensible: sí» sigue esperando el
aprobado del humano al lanzar.

## 8. Los `paths` de las skills de diseño

En Claude, el campo `paths` de las skills de diseño limita su activación a archivos web. En otros clientes el rol elige las skills por la descripción del encargo y la guía de área. Si la web vive en una
carpeta, cámbialo por ella en todas:

```bash
sed -i 's#^paths: .*#paths: ["web/**"]#' .claude/skills/*/SKILL.md
```

Solo las de diseño tienen esa línea. Sin web, bórralas (paso 4).

## 9. Las copias

En el bloque «Proyecto» de `herdr-feature.sh`, configura las dependencias públicas reproducibles en `setup` y el límite de copias en `max_copies`. Conserva las credenciales, la configuración local privada y los sockets en el home. La verificación prepara su propio entorno desechable. Si falta Herdr, abre la copia con la orden del adaptador protegido que muestra el lanzador. [Permisos de los agentes](permisos-codex.md)

## 10. Fusionar lo que ya existe

Si el proyecto ya tiene alguno de estos archivos, no se pisa:

- **Configuración de los agentes.** Conserva las listas `deny`, `ask`, `allow`
  y `env` de Claude. Si hay hooks de proyecto, incorpora sus comprobaciones al
  registro común antes de generar los archivos de ambos clientes. Revisa el
  diff y comprueba que el registro recoge cada operación anterior. Si el
  proyecto ya define otro `agent`, el humano elige el coordinador.
- **`CLAUDE.md`:** se le añaden las líneas de la plantilla (la sesión es el
  `leader`; `@AGENTS.md`). Lo que traía, si es una regla del código, va a
  `docs/architecture.md` o a `docs/conventions.md`; si es del producto, a
  «El producto».
- **`.gitignore`:** se le añaden las líneas de la plantilla.
- **Agentes o skills con el mismo nombre:** decide el humano cuál se queda.

## 11. Comprobar

Revisa los permisos de cada cliente habilitado, incluidos los secretos propios
del proyecto. Para Codex, sigue [Permisos](permisos-codex.md). Para habilitar
otro cliente, sigue [El arnés](arnes.md).

1. `./init.sh --check`, `./init.sh --status` y `./init.sh`, en verde.
2. Abre una sesión nueva con `./codex-home.sh`. Revisa que el selector de skills incluya `acordar`, `lanzar`, `construir` e `integrar`. Ejecuta `python3 tests/codex-permisos.py` para verificar el perfil. Si habilitas Claude, comprueba también sus permisos y sus skills en una sesión nueva.
3. Commit en el home. El push, con el aprobado del humano.
