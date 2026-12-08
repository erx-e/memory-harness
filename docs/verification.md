# Verificación

> El agente no dice «funciona»: lo demuestra con un comando. Y verifica en
> proporción al cambio, no al máximo posible.

> **Plantilla.** Los huecos `<...>` los rellena el leader contigo antes de tu
> primera feature (`docs/project-setup.md`); al rellenarla se quitan esta nota
> y el texto que solo explica cómo rellenar.

## Qué se verifica

Esta sección no se rellena: rige en todos los proyectos del arnés.

El tamaño de un cambio (`trivial`, `small`, `medium` o `large`) y quién lo
implementa están en `.claude/agents/leader.md` › Tamaño y riesgo. Un cambio
`trivial` solo pide `./init.sh` (y actualizar el test que compruebe el texto
que cambia); una `large` añade su spec y el reviewer. Con cualquier tamaño:

- **Tests: uno por regla y su borde** (el valor justo, que pasa, y el
  siguiente, que falla), más el caso que motivó el cambio. Una regla que vale
  para toda entrada (un cálculo, un redondeo, un dígito verificador, una ida
  y vuelta de escribir y leer, una transición de estado) lleva además su
  propiedad: un solo test con entradas generadas (`docs/conventions.md` ›
  Tests). Nada de barridos escritos a mano ni tests de rendimiento, salvo que
  el plan o el spec lo pidan; aun así, un caso representativo.
- **Todo cambio con lógica se intenta romper** (`small`, `medium` y
  `large`): al terminar la implementación, el adversary lo ataca con
  propiedades y bordes, y deja en el código un test en rojo por cada fallo
  (`.claude/agents/adversary.md`). Lo que rompe se arregla antes de pedir la
  aprobación, y sus tests se quedan.
- **Un chequeo que nunca se ha visto fallar no prueba nada.** Un test del
  adversary nace en rojo. Una propiedad que escribe quien implementa se ve
  fallar una vez: rompe la línea que protege, comprueba que falla y
  restáurala.
- **Levantar la app o servicios (contenedores, base de datos, API) y el
  navegador: en ningún tamaño por defecto.** Solo si algo no se puede
  comprobar de otra forma (tests, compilación, lectura del código) y el plan
  o el spec aprobado lo justifica. La excepción: un cambio que crea una
  pantalla o cambia su aspecto o su interacción se mira siempre en el
  navegador, con capturas y datos de prueba: lo hace el `ui_reviewer`, en un
  contexto limpio (`docs/ui-review.md`).
- **`./init.sh` completo, una vez por feature, al final** (y otra tras
  arreglar lo que falle o lo que rompa el adversary). Mientras trabajas, solo los tests que tocas. Lo
  ejecuta quien implementa; en verde, anota qué código comprobó, y quien
  venga después (leader, reviewer, el cierre) mira `./init.sh --status`, que
  dice si sigue valiendo. Solo se repite si el código cambió, y entonces solo
  la parte que cambió: tras arreglar la web, no vuelve a pasar la API
  (`./init.sh --todo` no salta nada).

**Ejemplo del fallo** (de un proyecto real con este arnés): una regex y dos
topes de longitud, unas 40 líneas, se verificaron con la base de datos en
Docker, un navegador automatizado en cuatro pantallas y 57 tests de una sola
regex (todo Unicode y ~87 000 cadenas): ~510k tokens entre todos los agentes.
Bastaba un test por regla y borde, la compilación y `./init.sh`.

## Tests

### Nivel 1 — <tipo de test> (obligatorio)

<Qué tiene que estar cubierto y con qué casos como mínimo.>

```bash
<comando que ejecuta estos tests>
```

### Nivel 2 — <tipo de test> (<cuándo es obligatorio>)

<Qué se verifica y contra qué entorno. Acompáñalo de un ejemplo corto. Si el
proyecto no lo necesita, borra este nivel.>

### Estado local de Cloudflare y Vercel

La configuración pública del proyecto, como `wrangler.jsonc`, se versiona y se verifica. Para usar Wrangler en desarrollo o ejecutar pruebas que creen `.wrangler/`, usa una copia temporal sin credenciales de despliegue y datos de prueba. Herdr rechaza las copias que contengan `.dev.vars`, sus variantes por entorno o los directorios locales `.wrangler/` y `.vercel/`. El verificador excluye esos archivos y directorios de su instantánea.

## Recorrido manual (excepcional)

Solo si el plan o el spec aprobado lo justifica. <Cómo arrancar la app (el
comando, desde la raíz del repositorio), dónde abrirla y cómo pararla; o «No
aplica: sin interfaz».> Para el navegador, `docs/ui-review.md`.

## Anti-patrones (no hacer)

Todos menos el último no se rellenan: rigen en todos los proyectos.

- ❌ «Compila, debería funcionar.» → falta el test de la regla, ejecutado.
- ❌ Cambiar la aserción de un test para que coincida con un resultado
  incorrecto. → se corrige el código.
- ❌ Cambiar o saltar un test del adversary para que pase. → se arregla la
  causa; si pide algo que el plan no pide, decide el humano.
- ❌ Una propiedad cuyo resultado esperado se calcula con el código que
  prueba. → sale de la regla.
- ❌ Silenciar un aviso del compilador o del linter para que pase. → se
  corrige la causa.
- ❌ Un test que solo comprueba que no se lanza una excepción. → comprueba el
  estado que queda.
- ❌ «Ese error ya estaba antes de mi cambio.» → si no compila o un test
  falla, nada se da por bueno: se arregla o se reporta.
- ❌ Marcar la feature como `done` sin pasar `./init.sh`.
- ❌ <Práctica que no cuenta como verificación en este proyecto.> → <qué hacer
  en su lugar>

## Trampas del entorno

Lo que falla al ejecutar o verificar por una razón que no está en el código
que se está cambiando: desde dónde hay que lanzar los comandos, variables de
entorno, herramientas que se comportan distinto en esta máquina, secretos.
Una fila por trampa, con el error literal para que se reconozca al verlo.

| Si haces esto | Pasa esto | Haz esto |
|---|---|---|
| Lanzar un comando desde una carpeta que no es la raíz del home | `./init.sh` y `./lint.sh` no se encuentran | Sitúate en la raíz del home: todo se lanza desde ahí, y lo de un repositorio de código lleva su carpeta delante (`-C <carpeta>`, `--prefix <carpeta>`) |
| Encadenar comandos con `&&` en una sola llamada de Bash | El permiso se evalúa sobre la cadena entera, no coincide con ninguna regla de `.claude/settings.json` y pide confirmación | Una llamada por comando; las independientes, en paralelo |
| Esperar `./init.sh` dentro de un script del REPL (Code Mode) sin darle un timeout | El script muere a los 10 minutos: se corta la espera y se pierde la salida, aunque haya terminado en verde | Lánzalo con un timeout propio de 9 minutos (`.timeout(540000)` detrás del comando): pasado ese tiempo sigue en segundo plano y el script continúa. Cuando acabe, `./init.sh --status` dice si quedó en verde: no lo repitas |
| Guardar `init.sh`, `lint.sh` o `herdr-feature.sh` con finales de línea de Windows (CRLF) | `$'\r': command not found` y el script no se ejecuta | No toques `.gitattributes`, que fuerza LF en los `.sh` |
| `playwright-cli run-code` con el código en la línea de comandos | Se queda esperando un permiso | `run-code --filename <archivo>`, con el archivo fuera de los repositorios |
| Trabajar desde una sesión en la nube | Puede no tener el stack del proyecto: no se compila ni se ejecuta `./init.sh` | Ahí, solo acordar, planificar o escribir un spec; implementar y verificar, en una sesión local |
| <comando o acción que parece correcta en este proyecto> | <error literal o efecto que produce> | <comando o acción correcta> |

Cuando descubras una trampa nueva, añádela aquí.

## Verificación final

`./init.sh` debe terminar con `[OK] Entorno listo`. Ejecuta a la vez una
parte por carpeta de código (`CODE_DIRS`, al principio de `init.sh`): su
`lint.sh` y sus pruebas (la función `pruebas` del mismo bloque), y dice cuánto
tardó cada bloque. La parte cuyo código (su carpeta, con lo que no tiene
commit, más `init.sh` y `lint.sh`) no cambió desde su última verificación en
verde no se repite: la avala esa. Si está en rojo, nada se cierra.