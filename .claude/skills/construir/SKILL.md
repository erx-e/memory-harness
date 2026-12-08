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
«Avance», sigue desde ahí. El coordinador te facilita el estado de Git de los repositorios afectados. Abre las instrucciones y las skills locales del área afectada antes de implementar.

## 2. Implementar

- **small:** tú, con las pruebas locales de la regla. El coordinador ejecuta la verificación completa al final.
- **medium y large:** el implementer, con la entrada y su fuente. Si responde
  `partial`, otro con lo que falta; si `blocked`, lee por qué y decide o avisa.
- **trivial:** el implementer prepara el cambio y avisa al coordinador para verificarlo.

## 3. Intentar romperlo

Todo cambio con lógica pasa por el **adversary**, una ronda. Con `BROKEN`, sus
tests se quedan en rojo y el arreglo es del implementer (tuyo en small); esos
tests no se cambian. Otra ronda solo si el arreglo cambió una interfaz pública.

**Pantalla** (se crea o cambia su aspecto o su interacción): después, el
**ui_reviewer**, como mucho dos rondas; la segunda mira solo lo arreglado.

**large o sensible:** el **reviewer** (hasta tres rondas). Si es sensible,
revisa también la seguridad del diff. Para una large revisa en profundidad el
código. El coordinador puede usar `/security-review` y `/code-review high` desde una sesión Claude del home que los tenga disponibles. En Codex u otro
cliente encarga cada revisión al reviewer con contexto nuevo: para seguridad,
revisa autorizaciones, límites de acceso y exposición de datos; para código,
regresiones y criterios de aceptación. Anota la evidencia y cómo se resolvió
cada hallazgo.

## 4. Verificar y entregar

1. Deja en la copia el resultado de las pruebas locales y el relevo. Cuando terminan tus ediciones, avisa al coordinador para que ejecute desde el home `python3 -IB arnes/verificar.py "<ruta-de-la-copia>"`. Si falla, subsana el fallo y pide otra verificación de la instantánea final.
2. El coordinador revisa el diff, incluidos los archivos nuevos y los preparados, y guarda el commit en `feat/<id>` en cada repo afectado. La guía de entrega describe los comandos. [Permisos](../../../docs/permisos-codex.md)
3. Entrega al home, con lo que el humano necesita para decidir sin abrir
   archivos:
   - **Qué cambió:** resume los archivos y el comportamiento. El coordinador comprueba el resumen con el diff del repo.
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

## Cuando el humano aprueba la integración

El coordinador comprueba la entrega, trae `main` a la rama de cada repo de la copia y verifica la instantánea si cambió. Si hay conflictos que requieren trabajo de producto, encarga el arreglo en la misma copia. Para una feature numérica gestiona el cierre y su commit. Para una acción conserva la entrega en «Para quien siga». La skill `integrar` del home gobierna el avance a `main` y el push.
