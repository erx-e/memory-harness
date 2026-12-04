# Convenciones de código

> Homogeneidad extrema. La IA predice mejor cuando el repositorio se parece
> a sí mismo en todas partes.

> **Plantilla.** Los huecos `<...>` los rellena el leader contigo antes de tu
> primera feature (`docs/project-setup.md`); al rellenarla se quitan esta nota
> y el texto que solo explica cómo rellenar. Ejemplo relleno:
> `docs/example/conventions.md`.

## Estilo <lenguaje>

Si un formateador o un linter ya aplica el formato, él es la norma: nombra la
herramienta y no repitas aquí lo que impone (longitud de línea, comillas,
orden de imports). Esta sección es para lo que solo se comprueba leyendo. La
herramienta se conecta en `lint.sh`, que ejecuta `./init.sh`: si no, nadie
la ejecuta y su norma vuelve a ser una instrucción en texto.

- **Versión:** <versión mínima del lenguaje o del runtime>
- **Formato automático:** <formateador o linter, el comando con que lo
  ejecuta `lint.sh` y el archivo donde se configura; o "ninguno">
- **Formato a mano:** <solo si no hay herramienta: longitud máxima de línea,
  comillas, orden y agrupación de imports. Si la hay, escribe "lo aplica la
  herramienta".>
- **Reglas que la herramienta no detecta:** <reglas que el revisor juzga
  leyendo el código, como la inmutabilidad exigida. Si una se puede
  comprobar sin juicio (un tipo o una API prohibidos, la forma de interpolar
  cadenas), va a `lint.sh` en lugar de aquí.>

## Nombres

| Tipo                    | Convención        | Ejemplo               |
|-------------------------|-------------------|-----------------------|
| Módulos / archivos      | <...>             | <...>                 |
| Clases / tipos          | <...>             | <...>                 |
| Funciones / variables   | <...>             | <...>                 |
| Constantes              | <...>             | <...>                 |
| Privadas                | <...>             | <...>                 |

## Estructura de archivo

<Con qué empieza cada archivo de código y cómo se agrupan sus imports.
Acompáñalo de un bloque de código de muestra.>

<Orden de los miembros dentro de una clase o de un módulo. Por ejemplo:
constantes, propiedades, constructor, métodos públicos y, al final, helpers
privados.>

## Tests

- <Dónde viven los tests y cómo se nombran sus archivos.>
- <Cómo se agrupan (clases, bloques, módulos).>
- <Qué recursos reales usan y cómo limpian tras de sí.>
- <Cómo se nombra cada test: el patrón y un ejemplo.>
- <Propiedades: con qué librería se escribe un test con entradas generadas,
  cómo se nombra y un ejemplo; cómo se suben sus iteraciones y cómo se
  repite un fallo, con comandos comprobados. Si todavía no hay librería,
  dilo y apúntalo como deuda en `progress/pending.md`.>
- Una propiedad genera entradas nuevas en cada ejecución, y su resultado
  esperado sale de la regla, no del código que se prueba: dos campos que
  deben cuadrar, una ida y vuelta de escribir y leer, o un cálculo
  independiente y más simple. Cuando falla, su entrada mínima se fija como
  un test normal, que queda de regresión, y se arregla la causa; si la
  feature no tocó ese código, el fallo es real igualmente: se reporta, no
  se repite la ejecución hasta que pase. Esta línea no se rellena.
- Cuántos: un test por regla y su borde, más el caso que motivó el cambio
  (`docs/verification.md`). Esta línea no se rellena: rige en todos los
  proyectos.


## Manejo de errores

El mecanismo (excepciones o tipos de resultado) lo fija
`docs/architecture.md` › Principios. Aquí va dónde se definen los errores y
cómo llegan al usuario.

<Qué errores define el dominio y en qué archivo o carpeta.>

<Cómo los traduce la capa externa, según el tipo de aplicación. En una
herramienta de consola: mensaje, canal de salida y código de salida. En una
API: código HTTP y cuerpo del error. En una app con pantallas: el estado de
error que ve el usuario.>

<Qué no llega nunca al usuario: trazas, mensajes internos, datos sensibles.>

## Interfaz web

Si el proyecto no tiene interfaz web, borra esta sección
(`docs/project-setup.md`). Si la tiene, rellena los huecos; desde «El diseño
ya tiene regla» no se rellena: rige en todos los proyectos con pantallas.

- <Nombres: en qué idioma va el dominio y en cuál las piezas técnicas, y cómo
  se nombra un componente y su archivo.>
- <Formato y análisis: el formateador y el linter de la web, el comando que
  arregla el formato y qué comprueba `lint.sh`.>
- <Estilos: de dónde salen los colores, las medidas y las familias (tokens o
  variables) y qué no se escribe como literal.>
- <Datos: por dónde pasa toda llamada a la API y cómo llegan sus errores a la
  pantalla.>
- <Módulos: qué puede importar de qué, y dónde va lo compartido.>
- <Tests de la web: con qué se escriben, cómo se nombran y dónde viven.>
- <El sistema de diseño: el archivo que lo recoge (por ejemplo, `DESIGN.md`),
  que se lee antes de tocar una pantalla y donde entra cada valor nuevo; o
  «Sin decidir todavía», con su `Q<n>`.>

El diseño ya tiene regla: antes de planear, construir o revisar una pantalla,
lee la skill que toque. Son carpetas de `.claude/skills/` que se leen como un
doc más; si una choca con el plan o el spec, con `AGENTS.md` › El producto,
con `docs/verification.md` o con el sistema de diseño del proyecto, mandan
estos. Para el diseño hay dos primordiales, que se leen primero y ganan a las
demás, cada una en lo suyo: taste-skill e Impeccable, en la dirección de
arte, la composición y el texto; las de Emil Kowalski, en el movimiento, la
interacción, el tacto en el teléfono, los saltos de la disposición y los
datos en el peor caso.

| Para | Skill | Cómo se usa |
|---|---|---|
| La dirección de arte y el acabado de toda pantalla: texto llano, un solo sistema, lo real a la vista y movimiento sobrio | `design-taste-frontend/` (taste-skill) | Lee su `SKILL.md` y, de `references/`, las que nombra para lo que la pantalla usa |
| Planear una pantalla (`shape`), criticarla (`critique`, `audit`) y rematarla (`polish`, `harden`, `adapt`…) | `impeccable/` | Lee su `SKILL.md` y la referencia del comando, en `reference/` |
| De apoyo: tipografía, composición, texto y los vicios de lo generado | `frontend-design/` | Lee su `SKILL.md` |
| Elegir estilo, paleta, tipografías, reglas de UX y pautas del stack de la web | `ui-ux-pro-max/` | `python3 .claude/skills/ui-ux-pro-max/scripts/search.py "consulta" --domain ux` (o `--design-system`, o `--stack` con el de la web: `react`, `vue`, `svelte`…). Recomienda; no decide |
| HTML, CSS y JavaScript de cliente al día: formularios, diálogos, tablas, accesibilidad, fechas y rendimiento | `modern-web-guidance/` | Antes de escribirlos, busca la guía por su nombre (`ls .claude/skills/modern-web-guidance/guides/*/`) y léela, con la general de su carpeta si la hay (`forms/forms.md`). Sin `npx` |
| El acabado de la interacción y del movimiento: si algo se anima, con qué curva y duración, cómo responde al pulsar, de dónde sale un desplegable | `emil-design-eng/` (Emil Kowalski) | La principal de las de Emil: lee su `SKILL.md` al planear, construir o revisar una pantalla |
| Construir una animación, o varias que se mueven juntas | `animate/`, `choreograph/` | Lee su `SKILL.md` y su `RECIPES.md` |
| Lo que se usa con el dedo: arrastrar, deslizar, hojas que suben, y que la web se sienta una app en el teléfono | `gestures/`, `mobile-native/` | Lee su `SKILL.md` en toda pantalla que se toca en el teléfono: todas se miran a 390 px |
| Una animación que pierde fotogramas | `animation-performance/` | Lee su `SKILL.md` |
| Revisar el movimiento de un cambio (el reviewer y el adversary) | `review-animations/` | Lee su `SKILL.md` y su `STANDARDS.md`: por defecto señala |
| Romper una pantalla con los peores datos: nombres larguísimos, listas vacías, cifras enormes (el adversary, y antes quien construye) | `break-ui/` | Lee su `SKILL.md` y su `CATALOG.md`; los datos, como dice abajo |
| Lo que salta mientras carga la pantalla o al pulsar | `fix-layout-shift/` | Lee su `SKILL.md` y su `CATALOG.md`; su script, como dice abajo |
| Auditar o podar el movimiento de toda la web | `improve-animations/`, `find-animation-opportunities/`, `remove-animations/` | Son acciones, no features (`.claude/agents/leader.md` › Acciones que no son features). Las dos primeras solo leen y proponen; `remove-animations` solo quita |
| Elegir una librería | `pick-ui-library/`; `ask-sonner/` si se usa Sonner | Como dice abajo |
| Convertir las correcciones del humano en reglas | `learn-taste/` | Al cerrar una feature de pantalla. Lo que saca va al sistema de diseño (dentro de una feature o como cambio trivial) o a `lint.sh` (`.claude/agents/leader.md` › Lo que se corrige dos veces), nunca a una skill nueva |
| Consulta: el nombre de un efecto, los principios de Apple para la web, qué skill usar | `animation-vocabulary/`, `apple-design/`, `ask-emil/` | Lee su `SKILL.md` |

De Impeccable, `scripts/impeccable` descarga un binario la primera vez y el
modo `live` puede lanzar otro agente sin permisos: no se usan sin que el
humano lo apruebe. Sin el lanzador, la skill sigue por su apartado «Launcher
unavailable».

De taste-skill, la paleta, las tipografías y los radios que reparte entran
como tokens del sistema de diseño del proyecto, no como literales. Una
pantalla nueva o cambiada se mira en el navegador, con capturas y datos de
prueba (`docs/ui-review.md`). Sus scripts (`consistency.mjs`, `check.mjs`,
`perf.mjs` y `gate.mjs`) cargan una URL sin iniciar sesión, con `CHROME_PATH`
en el Chromium de Playwright; una pantalla tras el login se mira con
`playwright-cli` y se contrasta con su lista (sección 5 de su `SKILL.md`).
`shoot.mjs` hace capturas, que siguen la regla de `docs/ui-review.md`, y
`photos.mjs` e `icons.mjs` acceden a la red: solo si el plan o el spec lo
justifica. `copy-lint.mjs` no abre navegador.

De Modern Web Guidance, la CLI de npm que manda su `SKILL.md` baja sin
versión fija y envía telemetría: no se usa sin que el humano lo apruebe. Vale
su criterio: lo que es Baseline «Widely available» va sin alternativa; lo
demás, con la que dé la guía.

De las de Emil Kowalski, la lista de `pick-ui-library` es la opción por
defecto en lo que cubre: no se construye a mano lo que ella resuelve. Cada
librería se nombra en el plan o el spec de su feature y entra con la
aprobación del humano; las aprobadas se anotan en el sistema de diseño. Lo
que el navegador ya hace bien sigue nativo, como pide Modern Web Guidance:
las ventanas con `<dialog>`, los desplegables con popover y los `<select>`.
`break-ui` monta sus peores datos tras un interruptor dentro de la app: aquí
no, van a los tests de la pantalla y, si hay que mirarlos, a los datos de la
app de prueba. El script de `fix-layout-shift` (`scripts/shifts.cjs`) se
copia fuera del repositorio, con su configuración y sus informes, y se lanza
con el `playwright-core` que ya esté instalado (`NODE_PATH=$(npm root -g)`),
nunca con `npm i -D` en el producto, contra la app de prueba, con
`CHROME_PATH` en el Chromium de Playwright y entrando por el formulario de
login en un `flow`. Su orden `login`, que espera a que entre una persona, no
se usa.

## Commits y pull requests

Cuándo se hace commit y cuándo push: `AGENTS.md` › Reglas comunes › Git.

<Cómo se escribe el mensaje de un commit: idioma, forma (imperativo, con o
sin prefijo), cuántos cambios caben en uno y un ejemplo.>

<Qué lleva un pull request: qué cambia y por qué, y lo que el proyecto exija
avisar (una migración, un cambio de una interfaz pública con su ejemplo). Si
el proyecto no los usa, dilo.>

## Comentarios

<Cuándo se permiten y cuándo no.>
