# AGENTS.md — Producto, mapa y reglas comunes

> Lo carga `CLAUDE.md` en cada sesión y en cada subagente: no lo vuelvas a
> leer. Lo que solo afecta a un rol está en su definición
> (`.claude/agents/<rol>.md`).

## El producto

> Para qué existe el proyecto y cuáles son sus límites. Solo cambia cuando
> cambia el rumbo o un límite, y no copia lo que vive en los documentos del
> mapa. Si una feature contradice algo de aquí, se discute aquí antes de
> acordarla.

> **Plantilla.** La rellena el leader preguntándote, antes de tu primera
> feature (`docs/project-setup.md`): el porqué y los límites no se deducen
> del código. Al rellenarla se quita esta nota. Ejemplo relleno:
> `docs/example/brief.md`.

<Qué es el proyecto y qué problema resuelve, en dos o tres frases.>

### Quién lo usa

| Usuario | Momento | Qué necesita |
|---|---|---|
| <quién> | <en qué situación lo usa> | <qué espera conseguir> |

### Qué SÍ hace

- <Capacidad que el proyecto ofrece o va a ofrecer.>

### Qué NO hace

- **<Lo que queda fuera.>** <Por qué, y qué tendría que pasar para
  reconsiderarlo.>

### Qué es sensible

Lo que toca dinero, datos personales, permisos o credenciales lo es siempre.
Además: <lo propio del proyecto que pide la aprobación del plan y un reviewer>.

### Cómo se mide el éxito

<Qué resultado demuestra que el proyecto cumple su propósito. No cuentes
actividad (features hechas); cuenta el efecto que buscas.>

## Mapa

| Archivo | Qué es | Quién lo lee |
|---|---|---|
| `feature_list.json` | La cola de features y las cerradas | El leader |
| `progress/current.md` | La feature en construcción: su estado y los cambios pedidos | El leader |
| `progress/pending.md` | Decisiones que esperan al humano (`Q<n>`) y deuda (`D<n>`) | El leader, cuando hace falta |
| `specs/<name>/plan.md`, `specs/<name>/spec.md` | Lo acordado de una feature o una acción: sus decisiones, su plan y su diseño (`plan.md`) y, si es `large`, su spec (`spec.md`) | Quien construye, ataca o revisa esa feature |
| `progress/impl_<name>.md`, `progress/adversary_<name>.md`, `progress/review_<name>.md` | Informes cortos del implementer (no en `small`), del adversary y del reviewer | El leader |
| `docs/architecture.md`, `docs/conventions.md` | Las reglas del código | Implementer, adversary, reviewer y spec_author |
| `docs/verification.md` | Qué verificar según el tamaño del cambio, y las trampas del entorno | Implementer, adversary y reviewer |
| `docs/lessons.md` | Trampas, callejones sin salida y decisiones que no se reabren | Todos, antes de «arreglar» algo que parece raro |
| `docs/project-setup.md` | Preparar el proyecto y retirar el ejemplo | El leader, una vez por proyecto |
| `docs/herdr.md` | Las copias: lanzarlas, qué cabe a la vez, entregar e integrar | El leader, antes de construir |
| `docs/graphify.md`, `docs/ui-review.md` | Guías puntuales: el grafo y el navegador | Solo si las necesitas |
| `init.sh`, `lint.sh` | `./init.sh`: verificación completa; `--status`: rápida, con el estado; `--check`: solo las validaciones; `--close <id>`: cierra la feature | Se ejecutan, no se leen |
| `herdr-feature.sh`, `herdr-lock.sh` | Lanzar la copia de una feature o acción; reservar un recurso compartido entre copias | Se ejecutan, no se leen |
| `src/`, `tests/` | El código de la aplicación y sus tests | Para implementar y verificar |
| `docs/example/`, `specs/example/`, `progress/example/` | El proyecto de muestra: sus docs, specs, informes y pendientes | Solo en features con `"example": true` |

## Reglas comunes

- **El humano habla con el home y decide dos veces:** qué se construye, antes
  de empezar, y si el resultado vale, al final. Entre medias no se le
  pregunta nada. Solo lo sensible (dinero, datos personales, permisos o
  credenciales, o lo que marque «El producto») lleva además su aprobación
  del plan o del spec, y reviewer.
- **Una feature en construcción a la vez** por carpeta, y nunca en el home si
  hay Herdr: cada una, en su copia (`docs/herdr.md`). Acordadas (`ready`)
  puede haber varias. Solo el leader cambia su `status`.
- **En `src/` y `tests/` escriben el implementer, el adversary (solo en
  `tests/`) y, en una feature `small`, el leader.** El hook H1 lo impone para
  `Edit` y `Write`; con Bash está igual de prohibido.
- **Nada se da por terminado sin `./init.sh` en verde**, y se ejecuta una vez
  por feature: lo lanza quien implementa, al terminar. Queda anotado qué
  código comprobó; los demás miran `./init.sh --status`, que dice si sigue
  valiendo, y solo lo repiten si el código cambió.
- **Verificación proporcional** (`docs/verification.md`): un test por regla y
  su borde. Levantar la app, contenedores o un navegador, solo si el plan o el
  spec lo justifican; un cambio de pantalla se mira siempre, con capturas y
  datos de prueba (`docs/ui-review.md`).
- **Git:** el commit no espera al humano: lo hace el leader cuando un plan o
  un spec queda listo (en el home) y cuando termina de construir una feature
  (en su rama). Integrar en `main` y hacer push, solo con su aprobación final.
- **Repositorio limpio:** sin temporales ni salidas de debug, y cada TODO cita
  `F-<id>`, `D<n>` o `Q<n>` (lo comprueba `lint.sh`).
- **No esquives un hook.** Si un mensaje `[harness]` te frena, corrige la
  causa o para y repórtalo.
- **Cita las features como `F-<id>`** (`F-12`, o `F-12 (export_csv)`).
- **Features de ejemplo.** Si tu feature lleva `"example": true`, lo suyo vive
  en la subcarpeta `example/` de cada área: sus docs son los de
  `docs/example/` (su producto, `docs/example/brief.md`, no «El producto» de
  este archivo), su spec, `specs/example/<name>/spec.md`, y sus informes y
  pendientes, los de `progress/example/`. Solo `progress/current.md` es único.
  El ejemplo lo retira el leader de una vez, con la confirmación del humano
  (`docs/project-setup.md`).
- **Para orientarte**, grep y lectura directa. El grafo (`graphify query` o
  `graphify explain`) ayuda en preguntas amplias sobre el código
  (`docs/graphify.md`).

## Flujo

```
pending → [entrevista y tamaño] → ⏸ HUMANO → plan (spec si es large; ⏸ HUMANO si es sensible) → ready → in_progress → [implementación → adversary (+ reviewer si es large)] → ⏸ HUMANO → done
```

Quién implementa depende del tamaño: una `small`, el leader en su misma
sesión, sin subagente; `medium` y `large`, el implementer, que recibe el
diseño ya decidido junto al plan o en el spec. Después, el adversary intenta
romper el cambio con tests, y lo que rompe se arregla antes de pedir la
aprobación. Un cambio trivial no es una feature: no entra en la cola ni
lleva plan; implementer → ⏸ HUMANO. Tampoco lo es una acción que deja
conocimiento y no código (una auditoría): tiene su plan y su copia. El detalle lo lleva el leader
(`.claude/agents/leader.md`).

## Hooks

- **H1:** `Edit` y `Write` en `src/` y `tests/`, solo el implementer, el
  adversary en `tests/` y, mientras hay una feature `small` en `in_progress`,
  la sesión principal; en `.claude/state/`, nadie.
- **En el home no se construye:** si hay Herdr, H1 bloquea a todos el código
  del home, y una copia no puede hacer push.
- **En cada mensaje del humano:** `./init.sh --turn` recuerda el flujo que toca
  (home o copia) y avisa si el mensaje viene de otra terminal.
- **Al iniciar la sesión:** `./init.sh --status` da el estado real del
  proyecto, que manda sobre lo escrito en `progress/`.
- **Al terminar cada turno:** `./init.sh --check` (las validaciones, sin el
  estado del trabajo). Si falla, no se puede terminar hasta resolverlo, o
  explicárselo al humano.
