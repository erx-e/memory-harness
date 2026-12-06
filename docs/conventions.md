# Convenciones de código

> Homogeneidad extrema. La IA predice mejor cuando el repositorio se parece
> a sí mismo en todas partes.

> **Plantilla.** Los huecos `<...>` los rellena el leader contigo antes de tu
> primera feature (`docs/project-setup.md`); al rellenarla se quitan esta nota
> y el texto que solo explica cómo rellenar.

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
usa la skill que toque con la herramienta `Skill` (su descripción dice cuándo,
y solo se ofrecen al trabajar en archivos de la web: su línea `paths`, que
`docs/project-setup.md` dice cómo ajustar); si una choca con el plan o el spec
aprobado, con `AGENTS.md` › El producto, con `docs/verification.md` o con el
sistema de diseño del proyecto, mandan estos. Para el diseño hay dos
primordiales, que se leen primero y ganan a las demás, cada una en lo suyo:
taste-skill e Impeccable, en la dirección de arte, la composición y el texto;
las de Emil Kowalski, en el movimiento, la interacción, el tacto en el
teléfono, los saltos de la disposición y los datos en el peor caso.

| Para | Skill |
|---|---|
| La dirección de arte y el acabado de toda pantalla: texto llano, un solo sistema, lo real a la vista y movimiento sobrio | `design-taste-frontend` (taste-skill) |
| Planear una pantalla (`shape`), criticarla (`critique`, `audit`) y rematarla (`polish`, `harden`, `adapt`…) | `impeccable` |
| De apoyo: tipografía, composición, texto y los vicios de lo generado | `frontend-design` |
| Elegir estilo, paleta, tipografías, reglas de UX y pautas del stack de la web (recomienda; no decide) | `ui-ux-pro-max` |
| HTML, CSS y JavaScript de cliente al día: formularios, diálogos, tablas, accesibilidad, fechas y rendimiento | `modern-web-guidance` |
| El acabado de la interacción y del movimiento: si algo se anima, con qué curva y duración, cómo responde al pulsar, de dónde sale un desplegable | `emil-design-eng` (la principal de las de Emil Kowalski) |
| Construir una animación, o varias que se mueven juntas | `animate`, `choreograph` |
| Lo que se usa con el dedo: arrastrar, deslizar, hojas que suben, y que la web se sienta una app en el teléfono (toda pantalla se mira a 390 px) | `gestures`, `mobile-native` |
| Una animación que pierde fotogramas | `animation-performance` |
| Revisar el movimiento de un cambio (el reviewer y el adversary) | `review-animations` |
| Romper una pantalla con los peores datos: nombres larguísimos, listas vacías, cifras enormes (el adversary, y antes quien construye) | `break-ui` |
| Lo que salta mientras carga la pantalla o al pulsar | `fix-layout-shift` |
| Auditar o podar el movimiento de toda la web: son investigaciones, no features; las dos primeras solo proponen y `remove-animations` solo quita | `improve-animations`, `find-animation-opportunities`, `remove-animations` |
| Elegir una librería | `pick-ui-library`; `ask-sonner` si se usa Sonner |
| Convertir las correcciones del humano en reglas, al cerrar una feature de pantalla: van al sistema de diseño o a `lint.sh`, nunca a una skill nueva | `learn-taste` |
| Consulta: el nombre de un efecto, los principios de Apple para la web, qué skill usar | `animation-vocabulary`, `apple-design`, `ask-emil` |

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

Cuándo se hace commit y cuándo push: `AGENTS.md` › Cómo se trabaja › Git.

<Cómo se escribe el mensaje de un commit: idioma, forma (imperativo, con o
sin prefijo), cuántos cambios caben en uno y un ejemplo.>

<Qué lleva un pull request: qué cambia y por qué, y lo que el proyecto exija
avisar (una migración, un cambio de una interfaz pública con su ejemplo). Si
el proyecto no los usa, dilo.>

## Comentarios

<Cuándo se permiten y cuándo no.>
