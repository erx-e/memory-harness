# Revisión de UI

> Procedimiento para comprobar una interfaz web. Lo sigue el `ui_reviewer`,
> que es quien mira las pantallas, y el `adversary` cuando ataca una
> interacción (sin capturas). Léelo solo cuando aplique.

**Cuándo aplica.** En todo cambio que crea una pantalla o cambia su aspecto o
su interacción: la mira el `ui_reviewer`, en un contexto limpio y después de
construida (mirarla quien la construyó, con toda su conversación encima,
costó en un proyecto real 12,7 millones de tokens en una sola feature). En el resto,
solo si el plan o el spec lo justifica. Una CLI de terminal no es una UI web:
su salida se revisa con los tests y ejecutándola.

## Qué vía usar

Elige la más ligera que compruebe lo que necesitas, y usa una sola vía por
comprobación:

| Vía | Para qué | Skill |
|-----|----------|-------|
| Procesos normales del sistema: `curl`, ejecutar la app, leer sus logs | Lo que se comprueba sin navegador: código de estado, cabeceras, redirecciones, HTML servido, respuestas de una API, errores del servidor | No tiene |
| `playwright-cli` (Playwright) | Flujos que necesitan navegador: formularios, navegación, pestañas, contenido que pinta JavaScript, vista móvil, Firefox o WebKit | `.claude/skills/playwright-cli/SKILL.md` |
| `chrome-devtools` (Puppeteer, de Google) | Diagnóstico en Chrome: auditoría Lighthouse (accesibilidad, SEO, buenas prácticas), estilos CSS aplicados, rendimiento, memoria, errores de consola con su línea en el código fuente | `.claude/skills/chrome-devtools-cli/SKILL.md` |

Antes de usar una de las dos CLI, lee su skill para conocer los comandos. Si
la skill choca con las reglas de este archivo, mandan estas reglas.

## Cómo

1. Arranca la app con el comando y la URL de `docs/verification.md` ›
   «Recorrido manual» (o de `progress/impl_<name>.md`, si la feature los
   cambia). Si no están documentados, no te los inventes: anota un hallazgo
   Menor («no está documentado cómo arrancar la UI para verificarla») y sigue
   con el resto del procedimiento. Si el proyecto tiene un guion de la app de
   prueba (un script que la levanta con datos inventados, saca las capturas y
   lo deshace todo al parar), se usa ese. Cada carpeta (el home y cada copia)
   arranca con su propia base y en puertos libres al arrancar, que imprime:
   dos copias miran pantallas a la vez sin esperarse.
   - **Escenarios:** los datos de prueba enseñan los estados que se miran: sin
     datos (los estados vacíos), con datos y con muchos datos.
   - **El mapa de pantallas,** si el proyecto lo tiene, dice qué pantallas
     hay, con qué rol, cómo se llega, sus estados y sus interacciones
     importantes: una feature que añade o cambia una ruta lo pone al día.
   - Lo que el guion no cubre (otra interacción, otro rol, un estado
     concreto) se sigue a mano con la vía elegida, sobre la app ya en marcha.
2. Trabaja con la vía elegida:
   - **Procesos normales**: solo comandos que leen, como `curl -s <url>` o
     `curl -sI <url>`. No cambies datos de la app ni archivos del
     repositorio.
   - **`playwright-cli`**: en modo headless (el de por defecto) y en la
     sesión por defecto. Comandos: `open`, `goto`, `snapshot`, `find`,
     `click`, `fill`, `type`, `press`, `select`, `check`, `hover`, `eval`,
     `console`, `requests`, `resize` y los de emulación. Para ver qué hay en
     la página, usa `snapshot` y `find`, que devuelven texto. Para atributos
     o estilos calculados, usa `eval`.
   - **`chrome-devtools`**: arráncala tú antes del primer comando, siempre
     con este bloque. Usa el Chromium de Playwright si está instalado (en
     WSL no hay Chrome) y desactiva el envío de URLs a Google (CrUX):

     ```bash
     CHROME=$(ls -d ~/.cache/ms-playwright/chromium-*/chrome-linux64/chrome 2>/dev/null | sort -V | tail -1)
     chrome-devtools start --performanceCrux=false --allowUnrestrictedPaths=false ${CHROME:+--executablePath "$CHROME"}
     ```

     Comandos: `new_page`, `navigate_page`, `list_pages`, `take_snapshot`,
     `click`, `fill`, `type_text`, `press_key`, `hover`, `evaluate_script`,
     `get_css_styles`, `list_console_messages`, `list_network_requests`,
     `get_network_request`, `emulate`, `resize_page`, `lighthouse_audit` y
     `performance_*`. Para ver qué hay en la página, usa `take_snapshot`,
     que devuelve texto.
3. Para cada `R<n>` de UI, reproduce el comportamiento y compáralo con lo que
   dice el requirement. Si no coinciden, es un hallazgo y se clasifica como
   cualquier otro.
4. Al terminar, cierra lo que abriste a mano: `playwright-cli close` y
   `rm -rf .playwright-cli` (ahí guarda esa CLI sus snapshots y logs), o
   `chrome-devtools stop`. Después para la app como indica
   `docs/verification.md` (o el guion, que borra su base). No pares servicios
   compartidos que pueda estar usando otra sesión.

**Herramientas.** Las dos CLI de arriba y las demás herramientas de prueba ya
instaladas. No se instala ninguna nueva sin que el plan o el spec lo diga. El
guion de la app de prueba, si lo hay, es de todos: lo que le falte se le añade
ahí, en una feature, en lugar de dejar scripts sueltos.

## Capturas de pantalla: permitidas con datos de prueba

Están autorizadas para todos los agentes: el aspecto de una
pantalla no se ve leyendo texto. Se hacen con `playwright-cli screenshot` o
`chrome-devtools take_screenshot` y se abren con `Read`.

- **Solo datos inventados.** Nunca con datos personales reales, credenciales
  ni tokens a la vista, ni contra producción.
- **Qué se mira**, en 1440 y 390 px de ancho: que el contenido no se estira ni
  se queda vacío, la jerarquía (qué se ve primero), la alineación, el
  contraste, los estados vacío, con datos y con muchos datos, y lo que pasa al
  interactuar (pasar, pulsar, arrastrar, abrir un panel).
- **Se juzga contra el sistema de diseño del proyecto** (`docs/conventions.md`
  › Interfaz web dice cuál). Un defecto visual es un hallazgo como cualquier
  otro, con la pantalla y el ancho.
- Se guardan fuera de los repositorios y se borran al terminar. Las que pida
  ver el humano se le enseñan.
- Vídeos, trazas y PDF, solo si una captura no basta, y se borran igual.
