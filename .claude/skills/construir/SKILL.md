---
name: construir
description: Construir en una copia la feature ready (o el cambio trivial) que trae la tarea de la sesión, desde in_progress hasta entregarla al home con sus pruebas. Úsala al arrancar una copia y al retomarla.
---

# Construir

Trabaja de forma autónoma dentro de lo acordado en `specs/<name>/`. Antes de
una acción sensible fuera de ese acuerdo, pide al home que consulte al humano.
Indica qué harías y qué datos o sistemas afectaría. Registra su respuesta en
el plan antes de actuar. Si otro punto sin decidir cambia el resultado, avisa al home.

## 1. Arranque

Pon la feature `in_progress` y su tamaño en `progress/current.md`. Si ya había
«Avance», sigue desde ahí (`git status` en el home y en cada repositorio de
código). Abre las instrucciones y las skills locales del área afectada antes de implementar.

## 2. Implementar

- **small:** tú, con sus tests, y `./init.sh` al final.
- **medium y large:** el implementer, con la entrada y su fuente. Si responde
  `partial`, otro con lo que falta; si `blocked`, lee por qué y decide o avisa.
- **trivial:** el implementer; después, tú `./init.sh`.

## 3. Intentar romperlo

Todo cambio con lógica pasa por el **adversary**, una ronda. Con `BROKEN`, sus
tests se quedan en rojo y el arreglo es del implementer (tuyo en small); esos
tests no se cambian. Otra ronda solo si el arreglo cambió una interfaz pública.

**Pantalla** (se crea o cambia su aspecto o su interacción): después, el
**ui_reviewer**, como mucho dos rondas; la segunda mira solo lo arreglado.

**large o sensible:** el **reviewer** (hasta tres rondas). Si es sensible,
revisa también la seguridad del diff. Para una large revisa en profundidad el
código. En Claude usa `/security-review` y `/code-review high`. En Codex u otro
cliente encarga cada revisión al reviewer con contexto nuevo: para seguridad,
revisa autorizaciones, límites de acceso y exposición de datos; para código,
regresiones y criterios de aceptación. Anota la evidencia y cómo se resolvió
cada hallazgo.

## 4. Verificar y entregar

1. `./init.sh` en verde para el código final (`--status` lo dice). Sin eso no
   se entrega (control (d)).
2. Commit en cada repo tocado, sin push.
3. Entrega al home, con lo que el humano necesita para decidir sin abrir
   archivos:
   - **Qué cambió:** `git -C <repo> diff --stat main...HEAD`.
   - **Toca el arnés:** si el diff toca `init.sh`, `lint.sh`, `herdr-feature.sh`
     o `.claude/`, dilo con esos archivos y por qué: lo que
     decide si está en verde no cambia en la misma entrega sin que él lo vea.
   - **Cómo se probó:** el resultado de `./init.sh`, lo que rompió el
     adversary y cómo se arregló, el veredicto del ui_reviewer y del reviewer.
   - **Qué no cubren las pruebas:** lo que solo verá él (un texto, un caso real).
   - **Riesgo** (bajo, medio o alto, y por qué) y **cómo se revierte**.
   - **Reglas que el plan no pedía** y lo que quedó fuera.
   Indica cómo aprobar la entrega desde el home: `$integrar <id>` en Codex, `/integrar <id>` en Claude.
4. Deja en `progress/current.md` el estado y «Para quien siga»: la sesión que
   integre o haga los cambios pedidos empieza desde disco.

## 5. Cambios pedidos

Van a «Cambios pedidos por el usuario» de `progress/current.md`. Si tocan
lógica, vuelve al paso 3; si no, al 4.

## Integrar (cuando el home dice «integra <id>»)

Trae `main` a tu rama en cada repo, `./init.sh` si cambió algo, y
para una feature numérica, `./init.sh --close <id>` (se niega sin la huella y, si tocó rutas sensibles, sin
el `APPROVED` del reviewer). Commit del cierre y avisa al home.
